"""Thoth's private Sol app socket and read-only actions."""
import os
import socketserver
from http.server import ThreadingHTTPServer
import json
from pathlib import Path
import sqlite3
import fetch

direct = Path('library-root').is_file()
if direct:
    fetch.base = Path(Path('library-root').read_text())
else:
    from setup_host import Setup
    from library_sync import active_library
    from setup_host import manage_get, manage_post, MANAGEMENT_GET, MANAGEMENT_POST
    data = Path(os.environ['SOL_APP_DATA'])
    fetch.base = active_library(data) or data/'managed'
fetch.books = fetch.base/'books'
import reader

def action(name, args):
    if (reader.base/'catalog.json').is_file():
        reader.catalog=reader.load_catalog()
    books = reader.catalog
    if name == 'thoth.search':
        q = args.get('query','').strip()[:128]
        hits = reader.search(q) if args.get('full') and q else {}
        offset = max(0,int(args.get('offset',0)))
        results = []
        for i,b in books.items():
            tags = [x for pair in b['tags'] for x in pair]
            if args.get('category') and args['category'] not in tags: continue
            if args.get('language') and args['language'] not in b['language'].split('; '): continue
            fields = [i,b['title'],b['author'],b['translator'],b['edition'],*tags]
            if q.casefold() not in ' '.join(fields).casefold() and i not in hits: continue
            item = {k:b[k] for k in ('id','title','language','format','author')}
            if i in hits: item.update(section=hits[i][0]+1, passage=hits[i][1])
            results.append(item)
        return dict(total=len(results), results=results[offset:offset+25])
    i = args['id']
    b = books[i]
    if name == 'thoth.edition':
        info = {k:v for k,v in b.items() if k not in ('parts','headings')}
        return dict(info,sections=len(b['parts']),file='/file/'+i,
                    related_ids=[x for x,v in books.items() if v.get('related')==i or b.get('related')==x])
    if name == 'thoth.cite':
        citation = {'id':i,'type':'book','URL':b['source'],'title':b['title'],
                    'language':b['language'],'edition':b['edition'],
                    }
        if b.get('date','')[:4].isdigit():
            citation['issued']={'date-parts':[[int(b['date'][:4])]]}
        for key in ('author','translator'):
            citation[key]=[{'literal':v} for v in b[key].split('; ') if v]
        return citation
    if name != 'thoth.read': raise KeyError(name)
    n = int(args['section'])
    if not 1 <= n <= len(b['parts']): raise ValueError()
    db = sqlite3.connect((fetch.base/'search.db').as_uri()+'?mode=ro',uri=True)
    try:
        row = db.execute('SELECT body FROM page WHERE book=? AND part=?',(i,n-1)).fetchone()
        return dict(id=i,section=n,text=row[0])
    finally:
        db.close()

class SolReader(reader.Reader):
    def log_message(self,*args):
        pass

    def reply(self,status,data):
        raw=json.dumps(data,ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type','application/json')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def handle_one_request(self):
        self.client_address=('local',0)
        super().handle_one_request()

    def allowed(self):
        if self.headers.get('Sol-Self')=='1': return True
        self.reply(403,{'error':{'code':'forbidden','message':'Private library'}})
        return False

    def do_GET(self):
        if not self.allowed(): return
        if not direct and self.path in MANAGEMENT_GET:
            return manage_get(self)
        super().do_GET()

    def do_POST(self):
        if not self.allowed(): return
        if not direct and self.path in MANAGEMENT_POST:
            return manage_post(self)
        name=self.path.removeprefix('/_sol/actions/')
        if name not in actions:
            return self.reply(404,{'error':{'code':'not_found','message':'Unknown action'}})
        try:
            size=int(self.headers.get('Content-Length',0))
            if not 0<=size<=65536: raise ValueError()
            args=json.loads(self.rfile.read(size) or '{}')
            if self.headers.get('Sol-Dry-Run')=='1':
                return self.reply(200,{'description':actions[name]})
            self.reply(200,action(name,args))
        except (KeyError,ValueError,TypeError,AttributeError):
            self.reply(400,{'error':{'code':'bad_request','message':'Check edition, section and arguments'}})

actions={a['name']:a['description'] for a in json.loads(Path('app.json').read_text())['actions']}
address=os.environ['SOL_APP_LISTEN']
if address.startswith('unix://'):
    path=Path(address[7:])
    if path.is_socket(): path.unlink()
    os.umask(0o077)
    server=socketserver.ThreadingUnixStreamServer(str(path),SolReader)
else:
    host,port=address.rsplit(':',1)
    if host!='127.0.0.1': raise ValueError('Expected Sol loopback')
    server=ThreadingHTTPServer((host,int(port)),SolReader)
if not direct:
    def ready(root):
        fetch.base=reader.base=root
        fetch.books=reader.books=root/'books'
        reader.catalog=reader.load_catalog()
        server.RequestHandlerClass=SolReader
    server.data=data
    server.ready=ready
    if not (fetch.base/'catalog.json').is_file():
        server.RequestHandlerClass=Setup
with server:
    server.serve_forever()
