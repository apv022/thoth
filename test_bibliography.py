"""Two independent loopback WebSocket relay stores and disposable profiles only."""
from contextlib import closing, ExitStack
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import threading
import unittest
from urllib.request import urlopen
from urllib.error import HTTPError

from nostr_sdk import Keys
from websockets.sync.server import serve
import bibliography as bib
from solis_nostr import sign, verify

ROOT=Path(__file__).resolve().parent
FIXTURE=ROOT/'samples/open-catalog.json'


def cli(folder,*args,secret=None,success=True):
    env=dict(os.environ)
    env.pop('SOLIS_SECRET',None)
    if secret:
        env['SOLIS_SECRET']=secret
    cmd=[sys.executable,ROOT/'bibliography.py','--profile',folder,*args]
    p=subprocess.run(cmd,env=env,capture_output=True,text=True,timeout=25)
    if (p.returncode==0)!=success:
        raise AssertionError((cmd,p.stdout,p.stderr))
    return p.stdout


class Relay:
    def __init__(self):
        self.events=[]
        self.filters=[]
        self.server=serve(self.handle,'127.0.0.1',0)
        self.url='ws://127.0.0.1:'+str(self.server.socket.getsockname()[1])
        self.thread=threading.Thread(target=self.server.serve_forever,daemon=True)
        self.thread.start()

    def handle(self,ws):
        request=json.loads(ws.recv(timeout=3))
        if request[0]=='EVENT':
            event=request[1]
            verify(event)
            self.events.append(event)
            ws.send(json.dumps(['OK',event['id'],True,'']))
        else:
            self.filters.append(request[2])
            for event in self.events:
                ws.send(json.dumps(['EVENT',request[1],event]))
            ws.send(json.dumps(['EOSE',request[1]]))

    def close(self):
        self.server.shutdown()
        self.thread.join(4)


class Tests(unittest.TestCase):
    def setUp(self):
        tmp=tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.base=Path(tmp.name)
        self.profile=self.base/'public'
        self.rows=json.loads(FIXTURE.read_bytes())['records']

    def test_normalization(self):
        with closing(bib.connect(self.profile)) as db:
            row=dict(self.rows[0],isbn='0-306-40615-2',doi='https://doi.org/10.1234/Test')
            other=dict(row,isbn='9780306406157',doi='10.1234/test')
            def batch(*rows):
                return bib.load(db,bib.encode(dict(schema=bib.SCHEMA,records=rows)).encode())
            self.assertEqual(batch(row,other),1)
            self.assertEqual(len(bib.search(self.profile,'978-0-306-40615-7')),1)
            self.assertEqual(len(bib.search(self.profile,'10.1234/test')),1)
            for bad in (dict(row,source='javascript:alert(1)'),dict(row,isbn='invalid'),
                        dict(row,private=True),dict(row,metadata_license='unknown'),
                        dict(row,author='conflicting author'),dict(row,aliases=['x']*11)):
                with self.assertRaises(ValueError):
                    batch(self.rows[1],bad)
            self.assertEqual(len(bib.search(self.profile)),1)
            with self.assertRaises(ValueError):
                batch(*([row]*501))
            with self.assertRaises(ValueError):
                bib.load(db,b' '* (bib.MAX_BYTES+1))

    def test_exchange_and_offline_roundtrip(self):
        private=self.profile/'catalog.json'
        self.profile.mkdir()
        private.write_text('[{"title":"Private title","id":"not-public"}]')
        self.assertIn('2 new',cli(self.profile,'import',FIXTURE))
        self.assertIn('0 new',cli(self.profile,'import',FIXTURE))
        key=Keys.generate()
        public=key.public_key().to_hex()
        secret=key.secret_key().to_hex()
        edition=bib.search(self.profile,'Japji')[0]
        cache=self.base/'received'
        with ExitStack() as stack:
            a,b=[stack.enter_context(closing(Relay())) for _ in range(2)]
            flags=['--relay',a.url,'--relay',b.url]
            cli(self.profile,'publish','not-public','--confirm-cc0',*flags,secret=secret,success=False)
            cli(self.profile,'publish',edition,*flags,secret=secret,success=False)
            self.assertFalse(a.events or b.events)
            result=cli(self.profile,'publish',edition,'--confirm-cc0',*flags,secret=secret)
            self.assertEqual(result.count('accepted'),2)
            self.assertEqual(a.events,b.events)
            event=a.events[0]
            self.assertNotIn('Private title',str(event))
            cli(self.profile,'publish',edition,'--confirm-cc0',*flags,secret=secret,success=False)
            self.assertEqual(len(a.events),1)
            a.events.extend([dict(event,sig='0'*128),dict(event,content='{}'),
                             sign(self.rows[0],Keys.generate())])
            b.events.append(sign(self.rows[0],key))
            result=cli(cache,'discover','--trust',public,*flags)
            self.assertIn('3 rejected',result)
            self.assertNotIn('search',a.filters[0])
            cli(self.base/'opt-in','discover','--trust',public,'--send-search','Japji',*flags)
            self.assertEqual(b.filters[-1]['search'],'Japji')
        # Relays now closed. No secret is passed to reading, backup or restore.
        self.assertEqual(len(bib.search(cache)),2)
        for term in ('ਜਪੁਜੀ','Jap Ji','Guru Nanak','ਗੁਰੂ ਨਾਨਕ'):
            self.assertIn(edition,cli(cache,'search',term))
        target=self.base/'backup.json'
        cli(cache,'export',target)
        self.assertNotIn('Private title',target.read_text())
        restored=self.base/'restored'
        cli(restored,'import',target)
        self.assertIn('0 new',cli(restored,'import',target))
        self.assertEqual(bib.search(restored),bib.search(cache))
        self.assertTrue(all(r['signer']==public for r in bib.search(restored)))
        bad=json.loads(target.read_bytes())
        bad['records'][0]['event']['sig']='0'*128
        target.write_text(json.dumps(bad))
        cli(self.base/'invalid','import',target,success=False)
        self.assertFalse(bib.search(self.base/'invalid'))

    def test_web(self):
        cli(self.profile,'import',FIXTURE)
        cli(self.profile,'index','node',ROOT/'samples/provider.json','--operator','example',
            '--authorized','--allow-provider','provider.example')
        (self.profile/'catalog.json').write_text('private fixture')
        p=subprocess.Popen([sys.executable,ROOT/'bibliography.py','--profile',self.profile,
                            'serve','--sample','--share-node-metadata','--port','0'],stdout=subprocess.PIPE,text=True)
        try:
            url=p.stdout.readline().strip()
            self.assertTrue(url.startswith('http://127.0.0.1:'))
            for path in ('/catalog.json','/file/daylight','/study-state','/queue.tsv',
                         '/epub/daylight/../../catalog.json','/bibliotheca.sqlite3'):
                with self.assertRaises(HTTPError) as failure:
                    urlopen(url+path,timeout=3)
                self.assertEqual(failure.exception.code,404)
            subprocess.run(['node',ROOT/'test_solis.cjs',url,'web'],check=True,timeout=90)
        finally:
            p.terminate()
            p.wait(timeout=5)
            p.stdout.close()


if __name__=='__main__':
    unittest.main()
