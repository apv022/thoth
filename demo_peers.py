"""Run two synthetic catalogs and an empty Bibliotheca profile on loopback."""
from contextlib import ExitStack, contextmanager
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from threading import Thread
import time

TOPICS={
 'Science':{'Astronomy':'Atlas of Distant Suns|The Night Meridian|Orbits of Light|A Sky in Motion|Reading Starlight|The Lunar Calendar',
            'Botany':'Leaf and Stem|A Field Guide to Mosses|Seeds of the Valley|Anatomy of a Fern|Wild Orchard|The Hidden Root'},
 'Literature':{'Poetry':'Copper Rain|The Last Red Kite|ਰਾਤ ਦੇ ਤਾਰੇ|The Quiet Hours','Fiction':'The Glass Harbour|Letters from June|The Cartographer’s Daughter|La maison bleue'},
 'History':{'Archaeology':'Beneath the Citadel|Shards and Symbols|The Bronze City','Maritime history':'Silk and Salt|Logbooks of the North|The Eastern Passage'},
 'Arts':{'Painting':'Making Ultramarine|Watercolour Studies|On the Painted Wall','Architecture':'Courtyards|Stones of the City|Light and Structure'},
 'Technology':{'Computing':'Data in Motion|Networks by Hand|The First Machines','Design':'The Open Workshop|Making a Map|Everyday Tools'},
 'Society':{'Education':'The Village School|Reading Together','Economics':'The Price of Tea|Rivers of Trade'},
 'Philosophy':{'Ethics':'An Ordinary Choice|What We Owe','Logic':'Proof and Practice|Forms of Reason'},
 'Travel':{'Maps':'Island Routes|The Silk Road Atlas','Expeditions':'The High Pass|A Journey Beyond the Snow Line'}}
AUTHORS=['Leila Noor','Dev Mehta','Ana Costa','Emil Hart','Simran Kaur','Jin Lee','Elisa Rossi','Noah West','Rosa Silva','Amir Khan']


def records():
    rows=[]
    for cat,subjects in TOPICS.items():
        for subject,titles in subjects.items():
            for title in titles.split('|'):
                i=len(rows)
                rows.append(dict(title=title,author=AUTHORS[i%10],edition='Demo edition',
                    category=cat,subject=subject,language='pa' if title.startswith('ਰ') else 'fr' if title.startswith('La ') else 'en',
                    date=str(1980+i%45),format=['print','epub','pdf','journal','map'][i%5]))
    return rows


ART=Path(__file__).parent/'samples/covers'


def attach_fixtures(server,rows,side):
    server.assets={}
    server.hits=[]
    server.rows=[]
    for i in [*range(side,len(rows),2),*([0] if side else [])]:
        row=rows[i].copy()
        server.rows.append(row)
        image=ART/f'{i}.png'
        if image.is_file():
            data=image.read_bytes()
            path=f'/covers/{i}.png'
            server.assets[path]=('image/png',data)
            row['cover']=dict(path=path,sha256=hashlib.sha256(data).hexdigest(),
                              rights='Original demo illustration · CC0')
        if i==side:
            data=(row['title']+'\n\nThe last star vanished as the first bird sang.\n'
                  'Original Bibliotheca Solis fixture · CC0\n').encode()
            path=f'/open/{i}.txt'
            server.assets[path]=('text/plain',data)
            row['access']=dict(kind='download',media='txt',path=path,bytes=len(data),
                               rights='Original demo text · CC0',sha256=hashlib.sha256(data).hexdigest())


class Peer(BaseHTTPRequestHandler):
    def do_GET(self):
        self.server.hits.append((self.path,self.headers.get('Referer'),self.headers.get('Cookie')))
        if self.path not in self.server.assets:
            return self.send_error(404)
        mime,data=self.server.assets[self.path]
        self.send_response(200)
        self.send_header('Content-Type',mime)
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Content-Length',str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def log_message(self,*args):
        pass

    def do_POST(self):
        size=int(self.headers.get('Content-Length','0'))
        if self.path!='/v1/search' or not 0<size<=2048:
            return self.send_error(400)
        data=json.loads(self.rfile.read(size))
        q=data['q'].casefold()
        self.server.requests.append((q,size,self.headers.get('Referer'),self.headers.get('Cookie')))
        if self.server.slow:
            time.sleep(.28)
            if q=='atlas':
                return self.send_error(503)
        matches=[r for r in self.server.rows if q in ' '.join(v for v in r.values() if isinstance(v,str)).casefold()]
        raw=json.dumps(dict(schema='bibliotheca-search/1',records=matches[:min(32,data['limit'])])).encode()
        self.server.responses.append(len(raw))
        self.send_response(200)
        self.send_header('Content-Type','application/json')
        self.send_header('Cache-Control','no-store')
        self.send_header('Access-Control-Allow-Origin','*')
        self.send_header('Content-Length',str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)


@contextmanager
def demo():
    with ExitStack() as stack:
        root=Path(stack.enter_context(tempfile.TemporaryDirectory()))
        peers=[]
        servers=[]
        rows=records()
        for i,name in enumerate(['East','West']):
            server=stack.enter_context(ThreadingHTTPServer(('127.0.0.1',0),Peer))
            attach_fixtures(server,rows,i)
            server.slow=bool(i)
            server.requests=[]
            server.responses=[]
            Thread(target=server.serve_forever,daemon=True).start()
            stack.callback(server.shutdown)
            servers.append(server)
            peers.append(dict(name='Synthetic '+name,origin=f'http://127.0.0.1:{server.server_port}'))
        path=root/'peers.json'
        path.write_text(json.dumps(peers))
        cmd=[sys.executable,Path(__file__).with_name('bibliography.py'),'--profile',root/'empty',
             'serve','--port','0','--peers',path]
        with subprocess.Popen(cmd,stdout=subprocess.PIPE,text=True) as app:
            try:
                yield app.stdout.readline().strip(),servers,root,app
            finally:
                app.terminate()


if __name__=='__main__':
    with demo() as (url,servers,root,app):
        print(url,flush=True)
        print("Temporary synthetic peer list",root/"peers.json",flush=True)
        app.wait()
