"""Synthetic responses only. All servers run on loopback."""
from contextlib import closing
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.request import urlopen

import bibliography as bib
import catalog_sources as src

ROOT=Path(__file__).resolve().parent
SAMPLE=ROOT/'samples/node.json'


class Tests(unittest.TestCase):
    def setUp(self):
        temp=tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.profile=Path(temp.name)

    def ingest(self,key,data):
        raw=data if isinstance(data,bytes) else bib.encode(data).encode()
        return src.ingest(self.profile,key,'example',raw)

    def test_adapters(self):
        ht=['test.123','allow','pd','000123']+['']*22
        ht[11],ht[18],ht[25]='Lighthouse','eng','Example'
        responses={
            'hathitrust':'\t'.join(ht).encode(),
            'ia':{'response':{'docs':[{'title':'Leaves','mediatype':'texts','identifier':'example',
                'access-restricted-item':False,'licenseurl':'https://creativecommons.org/publicdomain/mark/1.0/',
                'files':['ignored']}]}},
            'openlibrary':{'docs':[{'key':'/works/OL123W','title':'The Lake','author_name':['Example'],
                                    'first_publish_year':1891}]},
            'crossref':{'message':{'items':[{'title':['The Mountain'],'DOI':'10.1234/example',
                        'issued':{'date-parts':[[2020]]},'abstract':'ignored'}]}}}
        for provider,data in responses.items():
            self.assertEqual(self.ingest(provider,data),1)
            self.assertEqual(self.ingest(provider,data),0)
        rows=bib.search(self.profile,include_nodes=True)
        self.assertEqual({r['provider'] for r in rows},set(responses))
        self.assertTrue(all(r['metadataOnly'] and not r['parts'] for r in rows))
        self.assertNotIn('ignored',str(rows))
        self.assertEqual(len(bib.search(self.profile,'10.1234/example',include_nodes=True)),1)
        self.assertEqual(bib.search(self.profile),[])
        self.assertEqual(sum(r['availability']==src.OPEN for r in rows),2)
        with self.assertRaises(ValueError):
            bib.normalize(rows[0])
        with closing(bib.connect(self.profile)) as db:
            self.assertEqual(json.loads(bib.backup(db))['records'],[])
        responses['ia']['response']['docs'][0]['access-restricted-item']=True
        with self.assertRaises(ValueError):
            self.ingest('ia',responses['ia'])
        with self.assertRaises(ValueError):
            self.ingest('hathitrust',responses['hathitrust'].replace(b'allow',b'deny'))

    def test_authorized_provider(self):
        raw=(ROOT/'samples/provider.json').read_bytes()
        with self.assertRaises(ValueError):
            src.ingest(self.profile,'node','example',raw)
        allowed=['provider.example']
        for url in ['http://provider.example/a.txt','https://provider.example.evil.test/a.txt',
                    'https://provider.example@other.example/a.txt','https://provider.example/../a.txt',
                    'https://provider.example/a.txt?token=secret','https://provider.example/a.pdf']:
            with self.assertRaises(ValueError):
                src.ingest(self.profile,'node','example',
                           raw.replace(b'https://provider.example/books/sparrow.txt',url.encode()),allowed)
        for original,replacement in [(b'authorized',b'unknown'),(b'Original CC0 test text',b''),
                                     (b'"download"',b'"unknown"')]:
            with self.assertRaises(ValueError):
                src.ingest(self.profile,'node','example',raw.replace(original,replacement),allowed)
        self.assertEqual(src.ingest(self.profile,'node','example',raw,allowed),3)
        self.assertEqual(bib.search(self.profile),[])
        self.assertEqual({r['access']['kind'] for r in bib.search(self.profile,include_nodes=True)},
                         {'lend','reference','download'})

    def test_atomic_rejection(self):
        data=json.loads(SAMPLE.read_bytes())
        row=data['records'][0]
        for bad in [dict(file='x'),dict(source='javascript:bad'),dict(availability='read'),
                    dict(event={}),dict(source='https://example.org/?token=abc')]:
            with self.assertRaises(ValueError):
                self.ingest('node',dict(data,records=[row,dict(row,**bad)]))
        with self.assertRaises(ValueError):
            self.ingest('node',dict(data,records=[row]*501))
        with self.assertRaises(ValueError):
            self.ingest('node',b'x'*(bib.MAX_BYTES+1))
        for key in set(src.REGISTRY)-{'node','ia','hathitrust','crossref','openlibrary'}:
            with self.assertRaises(ValueError):
                self.ingest(key,data)
        self.assertEqual(bib.search(self.profile,include_nodes=True),[])

    def test_entry_points(self):
        cmd=[sys.executable,ROOT/'bibliography.py','--profile',self.profile]
        args=['index','node',SAMPLE,'--operator','example']
        self.assertNotEqual(subprocess.run(cmd+args,capture_output=True).returncode,0)
        for count in (1,0):
            self.assertIn(f'{count} new',subprocess.check_output(cmd+args+['--authorized'],text=True))
        self.assertIn('Sparrow',subprocess.check_output(cmd+['search','sparrow'],text=True))
        for share in (False,True):
            flags=['--share-node-metadata'] if share else []
            with subprocess.Popen(cmd+['serve','--port','0']+flags,stdout=subprocess.PIPE,text=True) as p:
                try:
                    url=p.stdout.readline().strip()
                    self.assertTrue(url.startswith('http://127.0.0.1:'))
                    for query in ('','?q=Sparrow'):
                        with urlopen(url+'/discovery'+query,timeout=4) as r:
                            self.assertEqual(len(json.load(r)['records']),int(share))
                finally:
                    p.terminate()
