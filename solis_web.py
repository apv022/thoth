"""Loopback-only, read-only Bibliotheca Solis web frontend. No network client."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import threading
from urllib.parse import parse_qs, urlsplit

import bibliography
from catalog_sources import REGISTRY
from peer_catalog import configured

ROOT = Path(__file__).resolve().parent
PUBLIC = {
    'ia': ('Internet Archive', 'archive.org', 'Open texts · PDF, EPUB, TXT'),
    'zenodo': ('Zenodo', 'zenodo.org', 'Open publications · PDF, EPUB, TXT'),
    'openlibrary': ('Open Library', 'openlibrary.org', 'Works, covers and borrowing information'),
    'doaj': ('DOAJ', 'doaj.org', 'Open access article references'),
    'crossref': ('Crossref', 'api.crossref.org', 'DOI references'),
    'openalex': ('OpenAlex', 'api.openalex.org', 'Research references · shared free quota'),
    'hathitrust': ('HathiTrust', 'catalog.hathitrust.org', 'Public domain · ISBN, OCLC or HT number only'),
}
# These original CC0 regression pages are opt-in. No library or file inputs.
PAGES = [
    ('First light', 'At dawn the librarian raised the blinds one slat at a time. Each stripe of light found a different shelf. By the time she reached the last window, the room was open for reading.'),
    ('At the window', 'Someone had left a pencil on the sill. Its shadow crossed a map of the river, a temporary bridge between two streets that had never met.'),
]


def assets(public, sample, local_cache=False):
    files = {'/': ('index.html', 'text/html; charset=utf-8'),
             '/icon.svg': ('sol/icon.svg', 'image/svg+xml'),
             '/style.css': ('style.css', 'text/css'),
             '/app.js': ('app.js', 'text/javascript'),
             '/peers.js': ('peers.js', 'text/javascript')}
    if public:
        files['/public.js'] = ('public.js', 'text/javascript')
        files['/public.css'] = ('public.css', 'text/css')
        files['/atalanta-1617.jpg'] = ('atalanta-1617.jpg', 'image/jpeg')
    if local_cache:
        files['/local-cache.js'] = ('local-cache.js', 'text/javascript')
    if sample:
        files['/epub-theme.css'] = ('epub-theme.css', 'text/css')
    routes = {path: (mime, (ROOT / filename).read_bytes()) for path, (filename, mime) in files.items()}
    if public:
        from package_web import build
        routes['/source.zip'] = 'application/zip', build()
        mime, html = routes['/']
        html = html.replace(b'<link rel="stylesheet" href="/style.css">',
                            b'<link rel="stylesheet" href="/style.css"><link rel="stylesheet" href="/public.css">')
        if local_cache:
            html = html.replace(b'<script src="/app.js">', b'<script src="/local-cache.js"></script><script src="/app.js">')
        routes['/'] = mime, html.replace(b'<script src="/app.js">',
                                         b'<script src="/public.js"></script><script src="/app.js">')
    catalog = []
    if sample:
        parts = []
        for i, (title, body) in enumerate(PAGES):
            name = f'{i}.xhtml'
            parts.append(name)
            html = f'<!doctype html><html lang="en"><meta charset="utf-8"><title>{title}</title><body><h1>{title}</h1><p>{body}</p></body></html>'
            routes['/epub/daylight/'+name] = 'text/html; charset=utf-8', html.encode()
        catalog.append(dict(id='daylight', title='Notes on Daylight', author='Bibliotheca Solis',
                            format='epub', edition='Reading sample', language='en', date='2026', source='',
                            rights='Original sample · CC0-1.0', parts=parts, headings=[t for t, _ in PAGES],
                            tags=[['Reading samples', 'Short prose']],
                            sha256=hashlib.sha256(json.dumps(PAGES).encode()).hexdigest(), sample=True))
    routes['/catalog'] = 'application/json', json.dumps(catalog).encode()
    return routes


class BoundedServer(ThreadingHTTPServer):
    request_queue_size = 32

    def __init__(self, *args):
        self.slots = threading.BoundedSemaphore(32)
        super().__init__(*args)

    def handle_error(self, request, client_address):
        # A disconnected client should not put IPs or request data in logs.
        import sys
        if not isinstance(sys.exception(), (ConnectionError, TimeoutError)):
            print('Request failed', file=sys.stderr, flush=True)

    def process_request(self, request, client_address):
        if not self.slots.acquire(blocking=False):
            self.shutdown_request(request)
            return
        try:
            request.settimeout(10)
            super().process_request(request, client_address)
        except BaseException:
            self.slots.release()
            raise

    def process_request_thread(self, request, client_address):
        try:
            super().process_request_thread(request, client_address)
        finally:
            self.slots.release()


def serve(profile, port, share_nodes=False, peer_file=None, share_selected=False, *,
          public=False, sample=False, local_cache=False):
    public = public or local_cache
    peers = configured(peer_file)
    sources = []
    coverage = dict(REGISTRY)
    if public:
        if any(not peer['origin'].startswith('https://') for peer in peers):
            raise ValueError('Public sites require HTTPS peers')
        for key, (name, host, description) in PUBLIC.items():
            if any(p['name'].casefold() == name.casefold() or p['origin'] == 'https://'+host for p in peers):
                raise ValueError('Peer conflicts with an official catalog')
            sources.append(dict(kind=key, name=name, origin='https://'+host, description=description))
            coverage[key] = 'On demand · ' + description
    routes = assets(public, sample, local_cache)
    origins = ' '.join(peer['origin'] for peer in sources+peers)
    images = (" https://archive.org https://covers.openlibrary.org https://*.us.archive.org"
              " https://*.eu.archive.org") if public else ''
    csp = (f"default-src 'self'; connect-src 'self' {origins}; img-src 'self'{images}; "
           "object-src 'none'; base-uri 'none'; frame-ancestors 'self'; form-action 'none'")

    class Web(BaseHTTPRequestHandler):
        server_version = 'Bibliotheca'
        sys_version = ''

        def log_message(self, *args):
            pass

        def end_headers(self):
            self.send_header('Referrer-Policy', 'no-referrer')
            self.send_header('Cache-Control', 'no-store')
            self.send_header('X-Content-Type-Options', 'nosniff')
            self.send_header('X-Frame-Options', 'SAMEORIGIN')
            self.send_header('Permissions-Policy', 'camera=(), microphone=(), geolocation=()')
            self.send_header('Content-Security-Policy', csp)
            if public:
                self.send_header('Cross-Origin-Embedder-Policy', 'credentialless')
                self.send_header('Cross-Origin-Opener-Policy', 'same-origin')
            if self.path.startswith('/epub/'):
                self.send_header('Content-Security-Policy', "sandbox allow-same-origin; default-src 'none'; style-src 'self'")
            super().end_headers()

        def do_GET(self):
            if len(self.path) > 2048:
                return self.send_error(414)
            try:
                url = urlsplit(self.path)
                if url.scheme or url.netloc or url.fragment:
                    return self.send_error(400)
                query = parse_qs(url.query, max_num_fields=8)
                q = query.get('q', [''])[0][:128].strip()
            except ValueError:
                return self.send_error(400)
            if url.path == '/discovery':
                try:
                    records = bibliography.search(profile, q, include_nodes=share_nodes,
                                                   include_selected=share_selected) if profile else []
                except (OSError, sqlite3.Error, ValueError):
                    return self.send_error(503)
                payload = dict(hosted=True, records=records, peers=peers, publicSources=sources,
                               coverage=coverage if not q else {})
                mime, raw = 'application/json', json.dumps(payload, ensure_ascii=False).encode()
            elif url.path == '/search' and sample:
                hits = {}
                for i, (title, body) in enumerate(PAGES):
                    if q and q.casefold() in (title+' '+body).casefold():
                        hits['daylight'] = [i, body]
                        break
                mime, raw = 'application/json', json.dumps(hits).encode()
            elif url.path in routes:
                mime, raw = routes[url.path]
            else:
                return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type', mime)
            if url.path == '/source.zip':
                self.send_header('Content-Disposition', 'attachment; filename="bibliotheca-solis-web.zip"')
            self.send_header('Content-Length', str(len(raw)))
            self.end_headers()
            if self.command != 'HEAD':
                self.wfile.write(raw)

        do_HEAD = do_GET

        def do_POST(self):
            self.send_error(405)

    with BoundedServer(('127.0.0.1', port), Web) as server:
        print(f'http://127.0.0.1:{server.server_port}', flush=True)
        server.serve_forever()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=8788)
    parser.add_argument('--peers', type=Path, help='Explicitly approved HTTPS catalog peers')
    parser.add_argument('--local-cache', action='store_true', help='Offer private, browser-local metadata caching')
    args = parser.parse_args()
    serve(None, args.port, peer_file=args.peers, public=True, local_cache=args.local_cache)
