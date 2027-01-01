"""First-run ZIP import, access boundaries and logo with disposable source data only."""
import hashlib
import http.client
import json
import os
from pathlib import Path
import socket
import sys
import subprocess
import tempfile
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from install_sol import stage
from test_reader_themes import fixtures


def check():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        source = root/'source'
        fixtures(source)
        with (source/'catalog.json').open() as stream:
            entries = json.load(stream)
        entries[0]['title'] = 'Plato fixture'
        (source/'catalog.json').write_text(json.dumps(entries))
        hosthome = root/'home'
        downloads = hosthome/'Downloads'
        downloads.mkdir(parents=True)
        data = root/'data'
        data.mkdir()
        shell = root/'app'
        shell.mkdir()
        stage(shell, portable=True)
        manifest = json.loads((shell/'app.json').read_text())
        assert manifest['paired_ui'] is True and manifest['ui'] == '/'
        assert manifest['scopes'] == [] and (shell/'LICENSE').is_file()
        assert (shell/manifest['icon']).is_file()
        # The real release pins are unchanged. Patch the staged disposable copy
        # to use checksums of locally generated, synthetic archives.
        archives = {}
        for name, names in [
            ('Thoth-reader.zip', ('catalog.json', 'search.db', 'books/epub.epub')),
            ('Thoth-pages.zip', ('books/pdf.pdf',)),
        ]:
            target = downloads/name
            with zipfile.ZipFile(target, 'w') as pack:
                for path in names:
                    pack.write(source/path, 'Thoth/library/local/'+path)
                # The importer must ignore scripts outside the data allowlist.
                pack.writestr('Thoth/library/local/not-a-book.py','raise RuntimeError()')
            archives[name] = hashlib.sha256(target.read_bytes()).hexdigest()
        with (shell/'library_data.py').open('a') as stream:
            stream.write('\nARCHIVES = '+repr(archives)+'\n')

        # Data provisioning can be tested independently where sockets are restricted.
        from sol import library_data
        previous = library_data.ARCHIVES
        library_data.ARCHIVES = archives
        try:
            target = root/'local-check'
            target.mkdir()
            bad = downloads/'Thoth-pages.zip'
            original = bad.read_bytes()
            bad.write_bytes(original+b'wrong digest')
            try:
                library_data.provision(target, downloads)
                raise AssertionError('A damaged archive was accepted')
            except ValueError:
                pass
            assert not (target/'v1.0.0').exists()
            bad.write_bytes(original)
            result = library_data.provision(target, downloads)
            assert result == target/'v1.0.0'
            assert (result/'books'/'pdf.pdf').is_file()
            assert (result/'books'/'epub.epub').is_file()
            assert not (result/'not-a-book.py').exists()
            assert library_data.provision(target, downloads) == result
            print('Local ZIP provisioning, digest verification, ignored scripts and idempotent import passed')
        finally:
            library_data.ARCHIVES = previous
        if '--data-only' in sys.argv:
            return
        address = root/'reader.sock'
        child = subprocess.Popen([str(shell/'thoth')], cwd=shell,
            env=dict(os.environ, HOME=str(hosthome), SOL_APP_LISTEN='unix://'+str(address), SOL_APP_DATA=str(data)))
        try:
            for _ in range(150):
                if address.is_socket():
                    break
                if child.poll() is not None:
                    raise RuntimeError('Portable Sol app exited')
                time.sleep(.025)

            def request(path, method='GET', args=None, headers=None):
                conn = http.client.HTTPConnection('localhost', timeout=15)
                conn.sock = socket.socket(socket.AF_UNIX)
                conn.sock.settimeout(15)
                conn.sock.connect(str(address))
                conn.request(method,path,json.dumps(args) if args is not None else None,
                             headers if headers is not None else {'Sol-Self':'1'})
                res = conn.getresponse()
                status, headers, body = res.status, dict(res.getheaders()), res.read()
                conn.close()
                return status, headers, body

            assert request('/',headers={})[0] == 403
            assert request('/icon.svg',headers={})[0] == 403
            assert b'Import both ZIPs' in request('/')[2]
            assert request('/icon.svg')[1]['Content-Type'] == 'image/svg+xml'
            assert request('/setup.css')[1]['Content-Type'].startswith('text/css')
            assert request('/setup.js')[1]['Content-Type'].startswith('text/javascript')
            for path in ('/guides.html','/guides.css','/guides.js','/guides.json'):
                assert request(path,headers={})[0] == 403
            guides=json.loads(request('/guides.json')[2])
            assert guides['setup'] and guides['available']==[] and 'index.md' in guides['pages']
            assert request('/study-state')[0] == 404
            assert not (data/'managed/catalog.json').exists()
            assert request('/get-book','POST',{'id':'1','reviewed':True},headers={'Sol-Self':'1','Sol-Agent':'test'})[0]==403
            assert request('/get-book','POST',{'id':'1','reviewed':False})[0]==400
            if '--data-only' not in sys.argv:
                # Model the actual paired Sol HTTP routing and CSP from
                # internal/daemon/paired_apps.go and internal/apphost/ui.go:
                # the peer transfer uses /p/paired-app-ui/thoth + app path,
                # then strips that prefix before forwarding to the app socket.
                # The browser sees the isolated origin, not the peer path.
                class Bridge(BaseHTTPRequestHandler):
                    def log_message(self,*args): pass
                    def do_GET(self):
                        if self.path=='/_sol/theme.css':
                            status,headers,body=200,{'Content-Type':'text/css'},b''
                        else:
                            peer='/p/paired-app-ui/thoth'+self.path
                            route=peer.removeprefix('/p/paired-app-ui/thoth')
                            status,headers,body=request(route)
                        self.send_response(status)
                        self.send_header('Content-Type',headers.get('Content-Type','text/plain'))
                        self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'")
                        self.send_header('Content-Length',str(len(body)))
                        self.end_headers();self.wfile.write(body)
                with ThreadingHTTPServer(('127.0.0.1',0),Bridge) as bridge:
                    thread=Thread(target=bridge.serve_forever,daemon=True);thread.start()
                    try:
                        subprocess.run(['node',str(Path(__file__).with_name('test_setup.cjs')),f'http://127.0.0.1:{bridge.server_port}'],check=True)
                    finally:
                        bridge.shutdown()
            assert request('/import','POST',headers={})[0] == 403
            assert request('/import','POST',headers={'Sol-Self':'1','Sol-Agent':'test'})[0] == 403
            assert request('/download','POST',headers={})[0] == 403
            archive = downloads/'Thoth-pages.zip'
            original = archive.read_bytes()
            archive.write_bytes(original+b'wrong digest')
            failed = request('/import','POST')
            assert failed[0] == 200 and b'Import failed' in failed[2]
            assert not (data/'v1.0.0').exists()
            archive.write_bytes(original)
            status, headers, _ = request('/import','POST')
            assert status == 303 and headers['Location'] == '/'
            assert (data/'v1.0.0'/'books'/'pdf.pdf').is_file()
            assert not (data/'v1.0.0'/'not-a-book.py').exists()
            assert b'shelf-nav' in request('/')[2] and b'reader-appearance' not in request('/')[2]
            assert b"const pageTheme=()=> 'dark'" in request('/app.js')[2]
            assert request('/icon.svg')[2] == (shell/'icon.svg').read_bytes()
            assert request('/file/pdf',headers={})[0] == 403
            assert request('/file/pdf')[2] == (source/'books'/'pdf.pdf').read_bytes()
            assert request('/epub/epub/first.xhtml')[0] == 200
            result = request('/_sol/actions/thoth.search','POST',{'query':'Plato'})
            assert result[0] == 200
            assert json.loads(result[2])['total'] == 1
            assert request('/_sol/actions/thoth.search','POST',{'query':'Plato'},headers={})[0] == 403
            assert request('/import','POST')[0] == 303
            print('Portable Sol import + checksum rejection, paired manifest, logo, private caller boundaries and Plato metadata search passed')
        finally:
            child.terminate()
            child.wait(timeout=10)


if __name__=='__main__':
    check()
