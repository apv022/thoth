from contextlib import contextmanager
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from urllib.request import urlopen

import bibliography as bib
import demo_peers
import selected_catalogs as selected
import test_reader_themes


@contextmanager
def serve(profile,flags):
    with subprocess.Popen([sys.executable,'bibliography.py','--profile',profile,'serve','--port','0',*flags],
                          stdout=subprocess.PIPE,text=True) as app:
        try:
            yield app.stdout.readline().strip()
        finally:
            app.terminate()


class Tests(unittest.TestCase):
    def test_limits_and_rollback(self):
        with tempfile.TemporaryDirectory() as tmp:
            profile=Path(tmp)
            pins=[dict(name=f'Demo {i}',origin=f'https://peer{i}.example') for i in range(5)]
            def page(i,rows):
                raw=bib.encode(dict(schema=selected.SCHEMA,peer=pins[i],records=rows)).encode()
                return selected.unpack(raw,[pins[i]],pins[i]['name'])
            data=demo_peers.records()
            for i in range(4):
                selected.update(profile,*page(i,data[:32]))
            self.assertEqual(len(selected.search(profile,'')),32)
            before=selected.catalogs(profile)
            for i,rows in [(4,data[:1]),(0,data[:33]),(0,[]),(0,[dict(data[0],doi='10.1000/test'),
                                                                 dict(data[1],doi='10.1000/test')])]:
                with self.assertRaises(ValueError):
                    selected.update(profile,*page(i,rows))
            with self.assertRaises(ValueError):
                selected.unpack(b' '*(selected.MAX_BYTES+1),pins,'Demo 0')
            self.assertEqual(selected.catalogs(profile),before)
            self.assertEqual(len(selected.search(profile,'')),32)

    def test_selection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root=Path(tmp)
            profile=root/'local'
            pins=root/'peers.json'
            with demo_peers.demo() as (url,servers,peer_root,app):
                shutil.copyfile(peer_root/'peers.json',pins)
                subprocess.run(['node','test_selected.cjs',url,'export',root],check=True,timeout=45)
                for server in servers:
                    self.assertEqual(server.hits,[])
                    self.assertEqual([q for q,*_ in server.requests],['','atlas'])
                self.assertFalse((peer_root/'empty').exists())
            # Servers have stopped. Every following step must work offline.
            cmd=[sys.executable,'bibliography.py','--profile',profile]
            def apply(name,page,expected=True):
                p=subprocess.run(cmd+['select','--peers',pins,'--peer','Synthetic '+name,
                                      '--authorized',root/(page+'.json')],capture_output=True,text=True)
                self.assertEqual(p.returncode==0,expected,p.stderr)
            apply('East','east')
            apply('West','west')
            apply('West','west')
            self.assertEqual(len(selected.search(profile,'')),50)
            self.assertEqual(bib.search(profile,include_nodes=True),[])
            self.assertEqual(len(selected.search(profile,'Atlas of Distant Suns')),1)
            self.assertEqual(len(selected.search(profile,'ਰਾਤ')),1)
            for flags in [[],['--share-node-metadata'],['--share-selected']]:
                with serve(profile,flags) as url:
                    with urlopen(url+'/discovery') as r:
                        self.assertEqual(len(json.load(r)['records']),50 if '--share-selected' in flags else 0)
                    if '--share-selected' in flags:
                        subprocess.run(['node','test_selected.cjs',url,'offline',root],check=True,timeout=45)
            old=selected.catalogs(profile)
            apply('West','east',False)
            sample=json.loads((root/'east.json').read_bytes())
            for records in ([],sample['records']*2,[dict(sample['records'][0],file='x')]):
                (root/'bad.json').write_text(json.dumps(dict(sample,records=records)))
                apply('East','bad',False)
            self.assertEqual(selected.catalogs(profile),old)
            apply('East','refresh')
            self.assertEqual(selected.catalogs(profile)[1],old[1])
            self.assertEqual(len(selected.search(profile,'')),26)
            self.assertEqual(len(selected.search(profile,'The Night Meridian')),1)
            self.assertFalse(selected.search(profile,'Seeds of the Valley'))
            print('selected SQLite bytes',(profile/selected.FILE).stat().st_size)
            print('two saved JSON pages bytes',sum((root/(p+'.json')).stat().st_size for p in ('east','west')))
            subprocess.run(cmd+['unselect','--peer','Synthetic East'],check=True,capture_output=True)
            self.assertEqual(len(selected.catalogs(profile)),1)
            self.assertEqual(len(selected.search(profile,'')),26)
            test_reader_themes.check(root)
