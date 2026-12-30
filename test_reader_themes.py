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

def fixture_pdf(cover=False):
    def stream(data, attrs=b''):
        return b'<< /Length %d ' % len(data) + attrs + b' >>\nstream\n' + data + b'\nendstream'
    objects = [
        b'<< /Type /Catalog /Pages 2 0 R >>',
        b'<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 280 360] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >>',
        b'<< /Type /Page /Parent 2 0 R /MediaBox [0 0 280 360] /Resources << /XObject << /Scan 8 0 R >> >> /Contents 7 0 R >>',
        b'<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
        stream(b'.08 .20 .32 rg 0 0 280 360 re f .95 .78 .48 RG 14 14 252 332 re S '
               b'.95 .78 .48 rg BT /F1 26 Tf 49 252 Td (Fixture EPUB) Tj ET '
               b'140 192 m 178 148 l 140 104 l 102 148 l h S 140 180 m 166 148 l 140 116 l 114 148 l h S'
               if cover else b'BT /F1 24 Tf 40 300 Td (Text PDF) Tj ET'),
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

def fixtures(data, artwork=False):
    books = data/'books'
    books.mkdir(parents=True)
    common = dict(author='',translator='',edition='Fixture',language='en',date='2026-01-01',
                  sha256='',source='http://localhost/',rights='Synthetic fixture',tags=[['Test','Test']])
    entries = [dict(common, id='epub', title='Fixture EPUB', format='epub', tags=[['Esotericism','Test']], parts=['first.xhtml','second.xhtml']),
               dict(common, id='pdf', title='Fixture PDF', format='pdf', tags=[['Religion','Test']], parts=['1','2'])]
    if artwork:
        entries.append(dict(common, id='plain', title='A Book of Quiet Hours', author='Sample Author', format='epub', parts=['text.xhtml']))
    (data/'catalog.json').write_text(json.dumps(entries))
    (books/'pdf.pdf').write_bytes(fixture_pdf())
    with zipfile.ZipFile(books/'epub.epub', 'w') as out:
        if artwork:
            out.writestr('META-INF/container.xml','<container><rootfile full-path="OPS/book.opf"/></container>')
            out.writestr('OPS/book.opf','<package><manifest><item properties="cover-image" href="Images/front%20art.png" media-type="image/png"/></manifest></package>')
            art=subprocess.check_output(['pdftoppm','-f','1','-singlefile','-scale-to','200','-png','-'],input=fixture_pdf(cover=True),stderr=subprocess.DEVNULL)
            out.writestr('OPS/Images/front art.png',art)
        out.writestr('first.xhtml','''<!doctype html><html><head>
<style>body{background:white;color:black} span{background:#fafafa;color:#080808}</style>
</head><body><p><span>Choose discernment</span></p><p><a href="second.xhtml">Next in book</a></p>
<img alt="color fixture" src="pixel.svg"></body></html>''')
        out.writestr('second.xhtml','<!doctype html><html><body><p>Second chapter</p>' + '<p>Long reading sample with flowing text. </p>' * 100 + '</body></html>')
        out.writestr('pixel.svg','<svg xmlns="http://www.w3.org/2000/svg" width="24" height="24"><rect width="24" height="24" fill="red"/></svg>')
    if artwork:
        with zipfile.ZipFile(books/'plain.epub','w') as out:
            out.writestr('META-INF/container.xml','<container><rootfile full-path="book.opf"/></container>')
            out.writestr('book.opf','<package><metadata><meta name="cover" content="front"/></metadata><manifest><item id="front" href="https://example.invalid/private.jpg" media-type="image/jpeg"/></manifest></package>')
            out.writestr('text.xhtml','<html><body><p>Text only</p></body></html>')
    with sqlite3.connect(data/'search.db') as db:
        db.execute('CREATE VIRTUAL TABLE page USING fts5(book,part,body)')
        db.execute('INSERT INTO page VALUES (?,?,?)', ('pdf',0,'Text PDF'))

def check_cover_cache(folder, data):
    from unittest.mock import patch
    import covers
    import sys
    catalog=(data/'catalog.json').read_bytes()
    original={p:p.read_bytes() for p in (data/'books').iterdir()}
    epub,pdf,plain=json.loads(catalog)
    with patch.object(covers,'MAX_ENTRIES',2):
        front=covers.cover(data,epub)
        assert front and front[0] in ('image/png','image/jpeg')
        with patch.object(covers,'extract',side_effect=AssertionError('Cache miss')):
            assert covers.cover(data,epub)==front
        assert covers.cover(data,pdf)[0]=='image/png'
        assert covers.cover(data,plain) is None
        with sqlite3.connect(data/'.thoth-covers/covers.sqlite3') as db:
            assert db.execute('SELECT count(*) FROM art').fetchone()==(2,)
    with patch.object(covers,'MAX_BYTES',1):
        assert covers.cover(data,epub,'refresh')
        with sqlite3.connect(data/'.thoth-covers/covers.sqlite3') as db:
            assert db.execute('SELECT count(*) FROM art').fetchone()==(0,)
    # Exercise EPUB 2 metadata and automatic invalidation after a new edition.
    with zipfile.ZipFile(data/'books/legacy.epub','w') as out:
        out.writestr('META-INF/container.xml','<container><rootfile full-path="book.opf"/></container>')
        out.writestr('book.opf','<package><metadata><meta name="cover" content="front"/></metadata><manifest><item id="front" href="front.png" media-type="image/png"/></manifest></package>')
        with zipfile.ZipFile(data/'books/epub.epub') as src:
            out.writestr('front.png',src.read('OPS/Images/front art.png'))
    legacy=dict(epub,id='legacy')
    assert covers.cover(data,legacy)==front
    (data/'books/legacy.epub').write_bytes(b'broken fixture')
    assert covers.cover(data,legacy) is None
    profile=folder/'cli'
    marker=profile/'apps/thoth/library-root'
    marker.parent.mkdir(parents=True)
    marker.write_text(str(data))
    command=[sys.executable,str(root/'thoth.py'),'--sol-dir',str(profile),'cover','epub']
    subprocess.run(command+['type'],check=True)
    assert covers.cover(data,epub) is None
    subprocess.run(command+['refresh'],check=True)
    assert covers.cover(data,epub)==front
    assert (data/'catalog.json').read_bytes()==catalog
    assert all(p.read_bytes()==raw for p,raw in original.items())

def illustrated_shelf(data):
    import demo_peers
    import html
    entries=json.loads((data/'catalog.json').read_text())
    shelf=[]
    for i,row in enumerate(demo_peers.records()):
        art=demo_peers.ART/f'{i}.png'
        if not art.is_file():
            continue
        key=f'demo-{i}'
        shelf.append(dict(entries[0],id=key,title=row['title'],author=row['author'],
                          edition='Synthetic EPUB',rights='Original fixture and illustration · CC0',
                          tags=[[row['category'],row['subject']]],parts=['text.xhtml']))
        with zipfile.ZipFile(data/'books'/f'{key}.epub','w') as out:
            out.writestr('mimetype','application/epub+zip')
            out.writestr('META-INF/container.xml','<container><rootfile full-path="book.opf"/></container>')
            out.writestr('book.opf','<package><manifest><item properties="cover-image" href="cover.png" media-type="image/png"/></manifest></package>')
            out.write(art,'cover.png')
            out.writestr('text.xhtml',f"<html><body><h1>{html.escape(row['title'])}</h1><p>The last star vanished as the first bird sang.</p></body></html>")
    shelf.sort(key=lambda b:(b['id']!='demo-0',b['title']))
    (data/'catalog.json').write_text(json.dumps(shelf+entries))


def check(selection=None,illustrated=False,paired=False):
    if not shutil.which('pdftoppm'):
        raise SystemExit('Install Poppler pdftoppm to run these PDF checks')
    with tempfile.TemporaryDirectory() as tmp:
        folder=Path(tmp)
        data=folder/'data'
        fixtures(data,artwork=True)
        check_cover_cache(folder,data)
        if illustrated:
            illustrated_shelf(data)
        from test_study import fixture
        from study import validate
        wireframes=fixture()
        validate(wireframes,True)
        (data/'wireframes.json').write_text(json.dumps(wireframes))
        shell=folder/'sol-app'
        shell.mkdir()
        stage(shell, portable=True)
        (shell/'library-root').write_text(str(data))
        if selection:
            (folder/'private').mkdir()
            shutil.copyfile(selection/'peers.json',folder/'private/selected-peers.json')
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
            assert request('/cover/epub',False)[0]==403
            assert request('/cover',body=b'{}',agent=True)[0]==403
            assert request('/cover',False,b'{}')[0]==403
            assert request('/cover/unknown')[0]==404
            assert request('/cover/plain')[0]==204
            assert request('/cover/epub')[1] in ('image/jpeg','image/png')
            assert request('/cover/pdf')[2].startswith(b'\x89PNG')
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
                    if paired:
                        subprocess.run(['node',str(root/'test_peers.cjs'),
                                        f'http://127.0.0.1:{bridge.server_port}','paired'],check=True,timeout=75)
                        return
                    if illustrated:
                        subprocess.run(['node',str(root/'test_local_art.cjs'),
                                        f'http://127.0.0.1:{bridge.server_port}'],check=True,timeout=75)
                        return
                    if selection:
                        assert request('/selected-peers.json')[0]==404
                        assert request('/selected-page',False,b'{}')[0]==403
                        assert request('/selected-page',body=b'{}',agent=True)[0]==403
                        assert request('/selected-page',body=b'{}')[0]==400
                        subprocess.run(['node',str(root/'test_selected.cjs'),
                                        f'http://127.0.0.1:{bridge.server_port}','sol',selection],check=True)
                        hit=json.loads(request('/_sol/actions/thoth.search',body=b'{"query":"Atlas of Distant Suns"}')[2])
                        assert hit['total']==1 and hit['results'][0]['metadataOnly']
                        key=hit['results'][0]['id']
                        assert request('/file/'+key)[0]==404
                        assert request('/selected-catalogs.sqlite3')[0]==404
                        return
                    subprocess.run(['node', str(root/'test_reader_themes.cjs'),
                                    f'http://127.0.0.1:{bridge.server_port}'],check=True)
                    import bibliography
                    from contextlib import closing
                    with closing(bibliography.connect(folder/'private')) as db:
                        assert bibliography.load(db,(root/'samples/open-catalog.json').read_bytes())==2
                    import catalog_sources
                    assert catalog_sources.ingest(folder/'private','node','example',(root/'samples/provider.json').read_bytes(),['provider.example'])==3
                    node=json.loads(request('/_sol/actions/thoth.search',body=b'{"query":"Sparrow"}')[2])['results'][0]
                    assert node['metadataOnly'] and node['id'].startswith('node-')
                    assert request('/file/'+node['id'])[0]==404
                    assert request('/discovery',False)[0]==403
                    hit=json.loads(request('/_sol/actions/thoth.search',body=b'{"query":"Japji"}')[2])
                    assert hit['total']==1 and hit['results'][0]['metadataOnly']
                    key=hit['results'][0]['id']
                    payload=json.dumps(dict(id=key)).encode()
                    assert json.loads(request('/_sol/actions/thoth.edition',body=payload)[2])['file'] is None
                    assert request('/file/'+key)[0]==404
                    subprocess.run(['node',str(root/'test_solis.cjs'),
                                    f'http://127.0.0.1:{bridge.server_port}','sol'],check=True)
                finally:
                    bridge.shutdown()
        finally:
            proc.terminate()
            proc.wait(timeout=10)

if __name__=='__main__':
    check()
