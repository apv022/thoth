"""Manage private library setup on a Sol app origin."""
from http.server import BaseHTTPRequestHandler
import json
from pathlib import Path
import threading
from guides import guides
from library_data import VERSION, provision
from library_sync import acquire, active_library, offerings, read_catalog

lock = threading.Lock()
error = ''
MANAGEMENT_GET = ('/library','/catalog-index','/setup.css','/setup.js')
MANAGEMENT_POST = ('/import','/get-book')
PAGE = """<!doctype html>
<html lang="en">
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Thoth · Get books</title>
<link rel="icon" type="image/svg+xml" href="/icon.svg">
<link rel="stylesheet" href="/_sol/theme.css">
<link rel="stylesheet" href="/setup.css">
</head><body><main>
<header><img src="/icon.svg" alt="" width="36" height="36"><h1>Thoth</h1></header>
<p>Your private offline reading room. <a href="/guides.html">Study guides</a> are ready before you get a book. Choose an edition below or import the full collection.</p>
<p id="library-ready" hidden><a href="/">Open reading room →</a></p>
<p id="full-ready" hidden>The complete local library is ready. <a href="/">Open it</a>.</p>
<section id="individual" class="card">
<h2>Get one book</h2>
<p>Browse the edition list without downloading the collection. An individual EPUB is fetched from Project Gutenberg, verified and saved on this Sol host for offline reading.</p>
<label><input id="rights" type="checkbox"><span>I have reviewed the chosen source and its rights for my location. The catalog records U.S. public-domain statements, not worldwide permission.</span></label>
<p><input id="query" type="search" aria-label="Search available books" placeholder="Title, author or topic…" maxlength="128"></p>
<p id="count" role="status">Opening edition catalog…</p><ul id="books"></ul>
<button id="more" type="button" hidden>Show more</button>
</section>
<section class="card">
<h2>Full offline collection (optional)</h2>
<p>Keep 5 GB free. For local import, put Thoth-reader.zip and Thoth-pages.zip in the Sol host user's Downloads folder. No GitHub CLI is needed.</p>
<form method="post" action="/import"><button type="submit">Import both ZIPs from Downloads</button></form>
<p>To populate the entire reviewed collection directly from its sources on the host, run <code>python3 thoth.py update</code> in the source checkout. It downloads only missing or changed editions, without a GitHub CLI.</p>
<p>STATUS</p><a href="/library">Refresh</a>
</section>
<p id="status" role="status"></p>
</main><script src="/setup.js"></script></body></html>"""


def reply_bytes(self, status, data, mime):
    self.send_response(status)
    self.send_header('Content-Type',mime)
    self.send_header('Content-Length',str(len(data)))
    self.send_header('X-Content-Type-Options','nosniff')
    self.end_headers()
    self.wfile.write(data)


def reply_json(self, status, data):
    reply_bytes(self,status,json.dumps(data,ensure_ascii=False).encode(),'application/json')


def manage_get(self):
    if self.headers.get('Sol-Self') != '1':
        return self.send_error(403)
    static = {'/icon.svg':('icon.svg','image/svg+xml'),
              '/guides.html':('guides.html','text/html; charset=utf-8'),
              '/guides.css':('guides.css','text/css; charset=utf-8'),
              '/guides.js':('guides.js','text/javascript; charset=utf-8'),
              '/setup.css':('setup.css','text/css; charset=utf-8'),
              '/setup.js':('setup.js','text/javascript; charset=utf-8')}
    if self.path in static:
        name,mime = static[self.path]
        return reply_bytes(self,200,Path(name).read_bytes(),mime)
    data = self.server.data
    if self.path == '/guides.json':
        # No catalog, library, or personal study store is needed for this view.
        return reply_json(self,200,dict(pages=guides(),available=[],setup=True))
    if self.path == '/catalog-index':
        full = (data/VERSION/'catalog.json').is_file()
        current=active_library(data)
        cached = {b['id'] for b in read_catalog(current)} if current else set()
        entries = [] if full else [{k:b.get(k) for k in ('id','title','author','translator','language','tags')}|{'cached':i in cached}
                   for i,b in offerings().items()]
        return reply_json(self,200,{'books':entries,'full':full,'ready':full or bool(cached)})
    if self.path not in ('/','/library'):
        return self.send_error(404)
    page = PAGE.replace('STATUS','Import in progress…' if lock.locked() else error).encode()
    return reply_bytes(self,200,page,'text/html; charset=utf-8')


def manage_post(self):
    global error
    if self.headers.get('Sol-Self') != '1' or self.headers.get('Sol-Agent'):
        return self.send_error(403)
    path = self.path
    if path not in MANAGEMENT_POST:
        return self.send_error(409, 'Open Thoth to install the library first')
    if not lock.acquire(False):
        if path == '/get-book':
            return reply_json(self,409,{'error':'A library operation is already running'})
        self.path='/library'
        return manage_get(self)
    failed = False
    try:
        error = ''
        if path == '/get-book':
            size = int(self.headers.get('Content-Length',0))
            if not 0 < size <= 2048:
                return reply_json(self,400,{'error':'Invalid request'})
            args = json.loads(self.rfile.read(size))
            if not isinstance(args,dict) or set(args) != {'id','reviewed'} or args['reviewed'] is not True:
                return reply_json(self,400,{'error':'Review this edition and its rights first'})
            if (self.server.data/VERSION/'catalog.json').is_file():
                return reply_json(self,409,{'error':'The full local collection is active'})
            root = acquire(self.server.data,args['id'])
            self.server.ready(root)
            return reply_json(self,200,{'cached':True})
        current=active_library(self.server.data)
        if current and current.name!=VERSION:
            error='Existing private books are active. Use the CLI update to add missing editions without replacing them.'
            failed=True
            self.path='/library'
        else:
            root = provision(self.server.data, Path.home()/'Downloads')
            self.server.ready(root)
    except Exception as exc:
        failed = True
        # Never put host paths, remote response bodies or untrusted input in HTML.
        if path == '/get-book':
            return reply_json(self,400,{'error':'Download or edition verification failed ('+type(exc).__name__+')'})
        error = ('Import failed (' + type(exc).__name__ + '). Check free space, both ZIPs '
                 'or GitHub release access and retry.')
    finally:
        lock.release()
    if failed:
        self.path='/library'
        return manage_get(self)
    self.send_response(303)
    self.send_header('Location','/')
    self.end_headers()


class Setup(BaseHTTPRequestHandler):
    def log_message(self,*args):
        pass

    def do_GET(self):
        manage_get(self)

    def do_POST(self):
        manage_post(self)
