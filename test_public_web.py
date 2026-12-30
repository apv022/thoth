"""Run the extracted package with the Python standard library and isolated browser fixtures."""
from contextlib import contextmanager
import hashlib
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from urllib.error import HTTPError
from urllib.request import Request, urlopen
from zipfile import ZipFile

import package_web
import solis_web


class PublicWeb(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.archive = package_web.build()
        with ZipFile(io.BytesIO(self.archive)) as z:
            z.extractall(self.root)
        self.site = self.root/package_web.NAME

    @contextmanager
    def server(self, *flags):
        command = [sys.executable, '-B', '-S', self.site/'solis_web.py', '--port', '0', *flags]
        with subprocess.Popen(command, cwd=self.root, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                              text=True) as server:
            try:
                url = server.stdout.readline().strip()
                self.assertTrue(url.startswith('http://127.0.0.1:'))
                yield url
            finally:
                server.terminate()
                remaining, errors = server.communicate(timeout=5)
                self.assertEqual(remaining+errors, '')

    def test_allowlist_and_reproducibility(self):
        self.assertEqual(self.archive, package_web.build())
        self.assertLess(len(self.archive), 250000)
        manifest = (self.site/'SHA256SUMS').read_text().splitlines()
        self.assertEqual(len(manifest), len(package_web.FILES)+1)
        for line in manifest:
            digest, name = line.split('  ', 1)
            self.assertEqual(hashlib.sha256((self.site/name).read_bytes()).hexdigest(), digest)
            self.assertFalse(name.endswith(('.db', '.sqlite3', '.pdf', '.epub')))
        rebuilt = self.root/'again.zip'
        subprocess.run([sys.executable, '-B', '-S', self.site/'package_web.py', rebuilt], check=True)
        self.assertEqual(self.archive, rebuilt.read_bytes())
        (self.site/'catalog.json').write_text('private marker')
        (self.site/'private.txt').write_text('private marker')
        with self.server() as origin:
            for path in ['/catalog.json', '/file/daylight', '/open/text.txt', '/epub/daylight/0.xhtml',
                         '/local-cache.js', '/private.txt', '/peers.json', '/.git/config',
                         '/..%2Fprivate.txt', '/proxy?url=https://example.org', '/v1/search',
                         '/metadata/record', '/covers/1.png', '/WEB.md', '/samples/provider.json']:
                with self.assertRaises(HTTPError) as error:
                    urlopen(origin+path, timeout=4)
                self.assertEqual(error.exception.code, 404, path)
            with self.assertRaises(HTTPError) as error:
                urlopen(origin+'/catalog', data=b'', timeout=4)
            self.assertEqual(error.exception.code, 405)
            with urlopen(origin+'/catalog') as r:
                self.assertEqual(json.load(r), [])
            with urlopen(origin+'/source.zip') as r:
                self.assertEqual(r.read(), self.archive)
            with urlopen(Request(origin+'/', method='HEAD')) as r:
                self.assertFalse(r.read())
                self.assertEqual(r.headers['Referrer-Policy'], 'no-referrer')
                self.assertEqual(r.headers['Cache-Control'], 'no-store')
                self.assertEqual(r.headers['Cross-Origin-Embedder-Policy'], 'credentialless')
                self.assertNotIn('unsafe-inline', r.headers['Content-Security-Policy'])
                self.assertNotIn('connect-src *', r.headers['Content-Security-Policy'])
            with urlopen(origin+'/discovery?q=private-test') as r:
                setup = json.load(r)
                self.assertEqual(setup['records'], [])
                self.assertEqual(set(p['kind'] for p in setup['publicSources']), set(solis_web.PUBLIC))
                self.assertNotIn('private-test', json.dumps(setup))
        self.assertFalse(any(self.site.rglob('*.sqlite3')))

    def test_browser(self):
        peers = self.root/'peers.json'
        peers.write_text('[{"name":"Museum","origin":"https://museum.example"}]')
        with self.server('--peers', peers) as hosted, self.server('--local-cache') as personal:
            subprocess.run(['node', 'test_public_web.cjs', hosted, personal], timeout=100, check=True)

    def test_reject_conflicting_or_local_origins(self):
        for name, origin in [('Test', 'http://127.0.0.1:4321'), ('Test', 'https://archive.org'),
                             ('Open Library', 'https://test.example')]:
            conf = self.root/'peers.json'
            conf.write_text(json.dumps([dict(name=name, origin=origin)]))
            with self.assertRaises(ValueError):
                solis_web.serve(None, 0, public=True, peer_file=conf)

    def test_contracts(self):
        subprocess.run(['node', 'test_public_bounds.cjs'], timeout=12, check=True)


if __name__ == '__main__':
    unittest.main()
