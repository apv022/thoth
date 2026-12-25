"""Isolated Sol socket + browser checks for dark EPUB/PDF pages.

Run with python3 test_reader_themes.py (Node Playwright + Chromium are test-only).
No personal library, Sol profile, or network access is needed.
"""
import http.client
import json
import os
from pathlib import Path
import shutil
import socket
import sqlite3
import subprocess
import tempfile
import time
import zipfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from threading import Thread

from install_sol import stage, root

def fixture_pdf():
    def stream(data, attrs=b''):
        return b'<< /Length %d ' % len(data) + attrs + b' >>\nstream\n' + data + b'\nendstream'
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 280 360] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 280 360] /Resources << /XObject << /Scan 8 0 R >> >> /Contents 7 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        stream(b'BT /F1 24 Tf 40 300 Td (Text PDF) Tj ET'),
        stream(b'q 280 0 0 360 0 0 cm /Scan Do Q'),
        stream(bytes((255, 0, 255, 255)), b'/Type /XObject /Subtype /Image /Width 2 /Height 2 /ColorSpace /DeviceGray /BitsPerComponent 8'),
    ]
    raw = b'%PDF-1.4\n'
    positions = [0]
    for i,obj in enumerate(objects,1):
        positions.append(len(raw))
        raw += b'%d 0 obj\n' % i + obj + b'\nendobj\n'
    start = len(raw)
    raw += b'xref\n0 %d\n0000000000 65535 f \n' % len(positions)
    raw += b''.join(b'%010d 00000 n \n' % p for p in positions[1:])
    return raw + b'trailer\n<< /Size %d /Root 1 0 R >>\nstartxref\n%d\n%%%%EOF\n' % (len(positions), start)

def fixtures(data):
    books = data/'books'
    books.mkdir(parents=True)
    common = dict(author='',translator='',edition='Fixture',language='en',date='2026-01-01',
                  sha256='',source='http://localhost/',rights='Synthetic fixture',tags=[['Test','Test']])
    entries = [dict(common, id='epub', title='Fixture EPUB', format='epub', tags=[['Esotericism','Test']], parts=['first.xhtml','second.xhtml']),
               dict(common, id='pdf', title='Fixture PDF', format='pdf', tags=[['Religion','Test']], parts=['1','2'])]
    (data/'catalog.json').write_text(json.dumps(entries))
    (books/'pdf.pdf').write_bytes(fixture_pdf())
    with zipfile.ZipFile(books/'epub.epub', 'w') as out:
        out.writestr('first.xhtml','''<!doctype html><html><head>
<style>body{background:white;color:black} span{background:#fafafa;color:#080808}</style>
</head><body><p><span>Choose discernment</span></p><p><a href="second.xhtml">Next in book</a></p>
<img alt="color fixture" src="pixel.svg"></body></html>''')
        out.writestr('second.xhtml','<!doctype html><html><body><p>Second chapter</p>' + '<p>Long reading sample with flowing text. </p>' * 100 + '</body></html>')
        out.writestr('pixel.svg','<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><rect width="24" height="24" fill="red"/></svg>')
    with sqlite3.connect(data/'search.db') as db:
        db.execute('CREATE VIRTUAL TABLE page USING fts5(book,part,body)')
        db.execute('INSERT INTO page VALUES (?,?,?)', ('pdf',0,'Text PDF'))

def check():
    if not shutil.which('pdftoppm'):
        raise SystemExit('Install Poppler pdftoppm to run these PDF checks')
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        data=folder/'data'
        fixtures(data)
        from test_study import fixture
        from study import validate
        wireframes=fixture()
        validate(wireframes,True)
        (data/'wireframes.json').write_text(json.dumps(wireframes))
        shell=folder/'sol-app'
        shell.mkdir()
        stage(shell, portable=True)
        (shell/'library-root').write_text(str(data))
        addr=folder/'reader.sock'
        proc=subprocess.Popen([str(shell/'thoth')],cwd=shell,env=dict(os.environ,SOL_APP_LISTEN='unix://'+str(addr),SOL_APP_DATA=str(folder/'private')))
        try:
            for _ in range(150):
                if addr.is_socket(): break
                if proc.poll() is not None: raise RuntimeError('Sol socket host exited')
                time.sleep(.025)
            def request(path, authenticated=True, body=None, agent=False):
                c=http.client.HTTPConnection('localhost', timeout=25)
                c.sock=socket.socket(socket.AF_UNIX)
                c.sock.settimeout(25)
                c.sock.connect(str(addr))
                headers={'Sol-Self':'1'} if authenticated else {}
                if agent:headers['Sol-Agent']='fixture'
                if body is not None:headers['Content-Type']='application/json'
                c.request('GET' if body is None else 'POST',path,body,headers)
                res=c.getresponse()
                result=(res.status,res.getheader('Content-Type'),res.read())
                c.close()
                return result
            for path in ('/study-state','/study-board'):
                assert request(path,False)[0]==403
                assert request(path,agent=True)[0]==403
            assert request('/study-edit',body=b'{}',agent=True)[0]==403
            assert request('/study-edit',False,b'{}')[0]==403
            assert request('/study/study.sqlite')[0]==404
            assert request('/_sol/actions/thoth.study_review',body=b'{}',agent=True)[0]==404
            assert request('/wireframes.json',False)[0]==403
            assert request('/%2e%2e/wireframes.json')[0]==404
            assert request('/.research.json')[0]==404
            assert request('/pdf-page/pdf?page=1',False)[0]==403
            for n in range(1, 3):
                status,mime,raw=request(f'/pdf-page/pdf?page={n}')
                assert status==200 and mime=='image/png' and raw.startswith(b'\x89PNG')
            assert request('/pdf-page/pdf?page=1&text=1')[2]==b'Text PDF'
            assert request('/pdf-page/pdf?page=2&text=1')[2]==b''
            assert request('/pdf-page/pdf?page=0')[0]==404
            assert request('/pdf-page/pdf?page=999999999')[0]==400
            assert request('/pdf-page/epub?page=1')[0]==404
            assert request('/file/pdf')[2]==fixture_pdf()
            assert b'reader-appearance' not in request('/')[2]
            assert b"const pageTheme=()=> 'dark'" in request('/app.js')[2]
            assert b'/icon.svg' in request('/')[2]
            assert request('/icon.svg')[0:2] == (200, 'image/svg+xml')
            assert b'<svg' in request('/icon.svg')[2]
            assert request('/icon.svg',False)[0]==403

            class BrowserBridge(BaseHTTPRequestHandler):
                """Stand in only for Sol's authenticated HTTP-to-socket bridge."""
                def do_POST(self):
                    size=int(self.headers.get('Content-Length',0))
                    status,mime,payload=request(self.path,body=self.rfile.read(size))
                    self.send_response(status)
                    self.send_header('Content-Type',mime)
                    self.end_headers()
                    self.wfile.write(payload)
                def do_GET(self):
                    if self.path=='/_sol/theme.css':
                        status,mime,payload=200,'text/css',b''
                    elif self.path=='/_sol/nav':
                        status,mime,payload=200,'application/json',b'{}'
                    else:
                        status,mime,payload=request(self.path)
                    self.send_response(status)
                    self.send_header('Content-Type',mime or 'text/plain')
                    self.send_header('Content-Security-Policy',"default-src 'self'; img-src 'self' data: blob:; media-src 'self' data: blob:; font-src 'self' data:; style-src 'self'; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'")
                    self.send_header('Content-Length',str(len(payload)))
                    self.end_headers()
                    self.wfile.write(payload)
                def log_message(self,*unused):
                    pass
            with ThreadingHTTPServer(('127.0.0.1',0),BrowserBridge) as bridge:
                thread=Thread(target=bridge.serve_forever,daemon=True)
                thread.start()
                try:
                    subprocess.run(['node', str(root/'test_reader_themes.cjs'),
                                    f'http://127.0.0.1:{bridge.server_port}'],check=True)
                finally:
                    bridge.shutdown()
        finally:
            proc.terminate()
            proc.wait(timeout=10)

if __name__=='__main__':
    check()
