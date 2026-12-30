from pathlib import Path
import subprocess
import unittest
from urllib.error import HTTPError
from urllib.request import urlopen

import demo_peers


class Tests(unittest.TestCase):
    def test_paired_policy(self):
        import os
        import test_reader_themes
        from unittest.mock import patch
        with demo_peers.demo() as (_,servers,root,app):
            with patch.dict(os.environ,SOLIS_PEERS=str(root/'peers.json')):
                test_reader_themes.check(paired=True)
            self.assertTrue(all(not s.requests and not s.hits for s in servers))

    def test_local(self):
        import test_reader_themes
        test_reader_themes.check(illustrated=True)

    def test_art_and_files(self):
        with demo_peers.demo() as (url,servers,root,app):
            origins=[f'http://127.0.0.1:{s.server_port}' for s in servers]
            size=len(servers[0].assets['/open/0.txt'][1])
            subprocess.run(['node','test_peer_art.cjs',url,*origins,str(size)],check=True,timeout=85)
            for i,server in enumerate(servers):
                self.assertTrue(all(not ref and not cookies for _,ref,cookies in server.hits))
                self.assertEqual([p for p,_,_ in server.hits if p.startswith('/open/')],[f'/open/{i}.txt']*2)
            for name in ['/open/0.txt','/open/1.txt','/covers/0.png','/samples/covers/0.png']:
                with self.assertRaises(HTTPError) as failure:
                    urlopen(url+name,timeout=2)
                self.assertEqual(failure.exception.code,404)
            self.assertFalse((root/'empty').exists())
