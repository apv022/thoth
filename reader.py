"""Loopback-only Thoth reader. Run from the repository root."""
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from urllib.parse import urlsplit,parse_qs,unquote
import sqlite3, mimetypes, json, re, shutil, zipfile, subprocess, threading
from contextlib import closing
from covers import cover
import bibliography
from catalog_sources import REGISTRY
from fetch import books,base,Path

def load_catalog():
    return {b['id']:b for b in json.loads((base/'catalog.json').read_text())}

catalog=load_catalog() if (base/'catalog.json').exists() else {}

def search(q,category='',tradition='',language='',format=''):
    if not q: return {}
    db=sqlite3.connect((base/'search.db').resolve().as_uri()+'?mode=ro',uri=True)
    try:
        constrained=any((category,tradition,language,format))
        allowed=''
        if constrained:
            ids=[i for i,b in catalog.items() if
                 (not language or b.get('language')==language) and
                 (not format or b.get('format')==format) and
                 (not (category or tradition) or any(
                    (not category or c==category) and (not tradition or t==tradition)
                    for c,t in b.get('tags',[])))]
            if not ids:return {}
            db.execute('CREATE TEMP TABLE allowed(book TEXT PRIMARY KEY)')
            db.executemany('INSERT INTO allowed VALUES (?)',((i,) for i in ids))
            allowed=' AND book IN (SELECT book FROM allowed)'
        if re.search('[\u3040-\u30ff\u3400-\u9fff]',q):
            rows=db.execute('SELECT book,part,substr(body,max(1,instr(body,?)-40),120) FROM page WHERE instr(body,?)'+allowed+' LIMIT 1500',(q,q))
        else:
            rows=db.execute("SELECT book,part,snippet(page,2,'‹','›','…',20) FROM page WHERE page MATCH ?"+allowed+' LIMIT 4000',('"'+q.replace('"','""')+'"',))
        hits={}
        for i,n,s in rows:
            if i in catalog: hits.setdefault(i,[n,s])
        return hits
    finally: db.close()

pdf_slots = threading.BoundedSemaphore(2)

class Reader(BaseHTTPRequestHandler):
    def headers_for(self,size,mime,epub=False):
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Content-Length',str(size))
        self.send_header('X-Content-Type-Options','nosniff')
        if epub:
            self.send_header('Content-Security-Policy',"sandbox allow-same-origin; default-src 'none'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; font-src 'self' data:; base-uri 'none'")
        self.end_headers()

    hosted = False
    peers = ()
    discovery_profile = None
    include_nodes = True
    include_selected = True
    selection_pins = ()

    def discovery(self, query):
        try:
            profile=self.discovery_profile or base
            rows=bibliography.search(profile,query[:128],include_nodes=self.include_nodes,
                                     include_selected=self.include_selected)
            result=dict(hosted=self.hosted,records=rows,peers=self.peers,coverage=REGISTRY if not query else {})
            if self.selection_pins and not query:
                import selected_catalogs
                result.update(selectionPins=self.selection_pins,selections=selected_catalogs.catalogs(profile))
        except (OSError,sqlite3.Error):
            return self.send_error(503)
        raw=json.dumps(result,ensure_ascii=False).encode()
        self.send_response(200)
        self.send_header('Cache-Control','private, no-store')
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def do_GET(self):
        global catalog
        if self.path=='/catalog': catalog=load_catalog()
        u=urlsplit(self.path)
        path=unquote(u.path)
        if path == '/discovery':
            return self.discovery(parse_qs(u.query).get('q',[''])[0])
        if path == '/icon.svg':
            file = Path('icon.svg') if Path('icon.svg').is_file() else Path('sol/icon.svg')
            if not file.is_file(): return self.send_error(404)
        elif path == '/wireframes.json':
            file=base/'wireframes.json'
            if file.is_symlink() or not file.is_file() or file.stat().st_size>8*1024**2:
                return self.send_error(404)
            self.send_response(200)
            self.send_header('Content-Type','application/json')
            self.send_header('Cache-Control','private, no-store')
            self.send_header('X-Content-Type-Options','nosniff')
            raw=file.read_bytes()
            self.send_header('Content-Length',str(len(raw)))
            self.end_headers()
            return self.wfile.write(raw)
        elif path in ['/board.js','/study.html','/study.css','/study.js','/','/queue.tsv','/catalog.json','/app.js','/peers.js','/style.css','/epub-theme.css','/navigation.js']:
            file=Path(path[1:] or 'index.html')
            if not file.is_file(): return self.send_error(404)
        elif path.startswith('/file/') and path[6:] in catalog:
            b=catalog[path[6:]]
            file=books/(b['id']+'.'+b['format'])
        elif path.startswith('/cover/'):
            return self.serve_cover(path[7:])
        elif path.startswith('/pdf-page/'):
            return self.pdf_page(path[len('/pdf-page/'):], parse_qs(u.query))
        elif path.startswith('/epub/'):
            i,_,name=path[6:].partition('/')
            if i not in catalog or catalog[i]['format']!='epub': return self.send_error(404)
            try:
                with zipfile.ZipFile(books/(i+'.epub')) as z: raw=z.read(name)
            except KeyError: return self.send_error(404)
            mime=mimetypes.guess_type(name)[0] or 'application/octet-stream'
            if mime in ('application/xhtml+xml','text/html'): mime='text/html; charset=utf-8'
            self.headers_for(len(raw),mime,True)
            return self.wfile.write(raw)
        elif path in ['/catalog','/search']:
            query=parse_qs(u.query)
            data=list(catalog.values()) if path=='/catalog' else search(query.get('q',[''])[0].strip()[:128],
                *(query.get(key,[''])[0][:128] for key in ('category','tradition','language','format')))
            raw=json.dumps(data,ensure_ascii=False).encode()
            self.headers_for(len(raw),'application/json')
            return self.wfile.write(raw)
        else: return self.send_error(404)
        with file.open('rb') as f:
            self.headers_for(file.stat().st_size,mimetypes.guess_type(str(file))[0])
            shutil.copyfileobj(f,self.wfile)

    def do_POST(self):
        if self.path != '/cover':
            return self.send_error(404)
        if self.headers.get('Sol-Agent') or self.headers.get_content_type() != 'application/json':
            return self.send_error(403)
        try:
            size = int(self.headers.get('Content-Length',0))
            if not 0 < size <= 512:
                raise ValueError()
            args = json.loads(self.rfile.read(size))
            if not isinstance(args['id'],str) or args['action'] not in ('refresh','type'):
                raise ValueError()
        except (KeyError,TypeError,ValueError):
            return self.send_error(400)
        return self.serve_cover(args['id'], args['action'])

    def serve_cover(self, edition, action=None):
        book = catalog.get(edition)
        if not book:
            return self.send_error(404)
        try:
            result = cover(base,book,action)
        except (OSError,ValueError,sqlite3.Error):
            return self.send_error(503)
        if action and result:
            # The lazy image GET will read the refreshed cache entry.
            result = ('application/json', b'{"artwork":true}')
        self.send_response(200 if result else 204)
        self.send_header('Cache-Control','private, no-store')
        self.send_header('X-Content-Type-Options','nosniff')
        if result:
            mime, raw = result
            self.send_header('Content-Type',mime)
            self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        if result:
            self.wfile.write(raw)

    def pdf_page(self, edition, query):
        book = catalog.get(edition)
        if not book or book['format'] != 'pdf':
            return self.send_error(404)
        page_arg = query.get('page', [''])[0]
        if not re.fullmatch(r'[0-9]{1,7}', page_arg):
            return self.send_error(400)
        page = int(page_arg)
        if not 1 <= page <= len(book['parts']):
            return self.send_error(404)
        if query.get('text') == ['1']:
            try:
                uri = (base/'search.db').resolve().as_uri() + '?mode=ro'
                with closing(sqlite3.connect(uri, uri=True)) as db:
                    row = db.execute('SELECT body FROM page WHERE book=? AND part=? LIMIT 1',
                                     (edition, page - 1)).fetchone()
            except sqlite3.Error:
                return self.send_error(404)
            raw = (row[0] if row and row[0] else '').encode('utf-8')
            self.headers_for(len(raw), 'text/plain; charset=utf-8')
            return self.wfile.write(raw)
        renderer = shutil.which('pdftoppm')
        if not renderer or not pdf_slots.acquire(blocking=False):
            return self.send_error(503)
        try:
            source = (books/(book['id']+'.pdf')).resolve()
            if not source.is_file(): return self.send_error(404)
            command = [renderer, '-f', str(page), '-l', str(page), '-singlefile',
                       '-scale-to', '1600', '-png', str(source)]
            rendered = subprocess.run(command, capture_output=True, timeout=15, check=True).stdout
            if not rendered.startswith(b'\x89PNG\r\n\x1a\n'):
                return self.send_error(422)
        except subprocess.TimeoutExpired:
            return self.send_error(504)
        except (OSError, subprocess.CalledProcessError):
            return self.send_error(422)
        finally:
            pdf_slots.release()
        self.headers_for(len(rendered), 'image/png')
        return self.wfile.write(rendered)

if __name__=='__main__':
    print('Thoth • http://127.0.0.1:8787',flush=True)
    ThreadingHTTPServer(('127.0.0.1',8787),Reader).serve_forever()
