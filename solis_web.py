"""Anonymous read-only front end. Only original CC0 demo pages can be served."""
import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from urllib.parse import urlsplit
import zipfile

PAGES = [
    ('First light', 'At dawn the librarian raised the blinds one slat at a time. Each stripe of light found a different shelf. By the time she reached the last window, the room was open for reading.'),
    ('At the window', 'Someone had left a pencil on the sill. Its shadow crossed a map of the river, a temporary bridge between two streets that had never met.'),
]


def sample(root):
    # Dedicated to the public domain under CC0-1.0. No private import or file path.
    books=root/'books'
    books.mkdir()
    file=books/'daylight.epub'
    parts=[]
    with sqlite3.connect(root/'search.db') as db, zipfile.ZipFile(file,'w') as archive:
        db.execute('CREATE VIRTUAL TABLE page USING fts5(book,part,body)')
        for i,(title,body) in enumerate(PAGES):
            name=f'{i}.xhtml'
            parts.append(name)
            archive.writestr(name,f'<!doctype html><html lang="en"><head><meta charset="utf-8"><title>{title}</title></head><body><h1>{title}</h1><p>{body}</p></body></html>')
            db.execute('INSERT INTO page VALUES (?,?,?)',('daylight',i,title+' '+body))
    record=dict(id='daylight',title='Notes on Daylight',author='Bibliotheca Solis',
                format='epub',edition='Reading sample',language='en',date='2026',source='',
                rights='Original sample · CC0-1.0',parts=parts,headings=[t for t,_ in PAGES],
                tags=[['Reading samples','Short prose']],sha256=hashlib.sha256(file.read_bytes()).hexdigest(),
                sample=True)
    (root/'catalog.json').write_text(json.dumps([record]))


def serve(profile,port,share_nodes=False,peer_file=None,share_selected=False):
    from peer_catalog import configured
    trusted=configured(peer_file)
    origins=' '.join(p['origin'] for p in trusted)
    import fetch
    profile=profile.resolve()
    os.chdir(Path(__file__).resolve().parent)
    with tempfile.TemporaryDirectory() as temp:
        # Set the root before importing the reader, which loads its catalog on import.
        fetch.base=Path(temp)
        fetch.books=fetch.base/'books'
        sample(fetch.base)
        import reader
        class Public(reader.Reader):
            hosted=True
            peers=trusted
            include_nodes=share_nodes
            include_selected=share_selected
            discovery_profile=profile

            def log_message(self,*args):
                pass

            def end_headers(self):
                self.send_header('Referrer-Policy','no-referrer')
                self.send_header('X-Content-Type-Options','nosniff')
                self.send_header('Content-Security-Policy',f"default-src 'self'; connect-src 'self' {origins}; object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'self'")
                super().end_headers()

            def do_GET(self):
                if urlsplit(self.path).path not in {
                        '/','/style.css','/app.js','/peers.js','/icon.svg','/catalog','/discovery',
                        '/search','/epub-theme.css','/epub/daylight/0.xhtml','/epub/daylight/1.xhtml'}:
                    return self.send_error(404)
                super().do_GET()

            def do_POST(self):
                self.send_error(405)

        with reader.ThreadingHTTPServer(('127.0.0.1',port),Public) as server:
            print(f'http://127.0.0.1:{server.server_port}',flush=True)
            server.serve_forever()
