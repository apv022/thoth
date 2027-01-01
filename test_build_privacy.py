"""Maintenance tools must leave owner material alone. Uses synthetic files only."""
from contextlib import chdir, closing, redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from unittest import TestCase, main
from unittest.mock import patch
from zipfile import ZipFile

import build
import bundle
import fetch
from library_sync import digest, import_private, read_catalog, sync_one
from test_library_sync import make_epub


class BuildTests(TestCase):
    def setUp(self):
        self.enterContext(chdir(self.enterContext(TemporaryDirectory())))
        self.enterContext(redirect_stdout(StringIO()))
        self.enterContext(patch.object(build,'HELD',{}))
        self.root=Path('library/local')
        (self.root/'books').mkdir(parents=True)
        (self.root/'pd').write_text('123\n')
        Path('sources').mkdir()
        Path('sources/gaps.tsv').write_text('')
        Path('sources/science.tsv').write_text('123\tTest\n')
        Path('sources/titles.tsv').write_text('123\tReviewed fixture\n')
        Path('sources/editions.json').write_text('{}')
        self.source=self.root/'books/123.epub'
        make_epub(self.source,'Public specimen. '*20)
        build.build()

    def test_rebuilding_replaces_managed_pages(self):
        entry=json.loads(Path('catalog.json').read_text())[0]
        with sqlite3.connect(self.root/'search.db') as db:
            db.execute('DELETE FROM cache')
        (self.root/'catalog.json').write_text('[]')
        self.assertEqual(sync_one(self.root,entry),'indexed')
        build.build()
        with closing(sqlite3.connect(self.root/'search.db')) as db:
            self.assertEqual(db.execute('SELECT book,part FROM page').fetchall(),[('123',0)])

    def test_sync_invalidates_source_build_cache(self):
        entry=json.loads(Path('catalog.json').read_text())[0]
        original=self.source.read_bytes()
        replacement=Path('second.epub')
        make_epub(replacement,'Other specimen. '*20)
        entry['sha256']=digest(replacement)
        self.assertEqual(sync_one(self.root,entry,
            lambda _,dest:dest.write_bytes(replacement.read_bytes())),'downloaded')
        self.source.write_bytes(original)
        build.build()
        with closing(sqlite3.connect(self.root/'search.db')) as db:
            self.assertIn('Public specimen',db.execute('SELECT body FROM page').fetchone()[0])

    def test_missing_illustrations_leave_room_for_retry(self):
        plain=self.source.read_bytes()
        self.source.unlink()
        with patch.dict(fetch.ILLUSTRATED,{'123':3}), patch.object(fetch,'wait_turn',return_value=True), \
                patch('library_sync.fetch_book',side_effect=lambda _,path:path.write_bytes(plain)) as obtain:
            fetch.acquire('123')
            obtain.assert_called_once()
            self.assertFalse(self.source.exists())
            self.assertFalse(self.source.with_suffix('.part').exists())

    def test_mixed_library_is_preserved(self):
        private=Path('owner.epub')
        make_epub(private,'Private specimen. '*20)
        identifier,created=import_private(self.root,private)
        self.assertTrue(created)
        before=read_catalog(self.root)
        manifest=Path('catalog.json').read_bytes()
        with self.assertRaisesRegex(ValueError,'private imports'):
            build.build()
        with self.assertRaisesRegex(ValueError,'personal'):
            bundle.bundle(Path('example.zip'))
        self.assertFalse(Path('example.zip').exists())
        self.assertEqual(before,read_catalog(self.root))
        self.assertEqual(manifest,Path('catalog.json').read_bytes())
        with closing(sqlite3.connect(self.root/'search.db')) as db:
            self.assertIn('Private specimen',db.execute(
                'SELECT body FROM page WHERE book=?',(identifier,)).fetchone()[0])

    def test_orphaned_managed_and_private_sections(self):
        with sqlite3.connect(self.root/'search.db') as db:
            db.execute("INSERT INTO page VALUES ('999',0,'Earlier edition')")
        build.build()
        with sqlite3.connect(self.root/'search.db') as db:
            self.assertEqual(db.execute('SELECT book FROM page').fetchall(),[('123',)])
            db.execute("INSERT INTO page VALUES ('local-example',0,'Private')")
        with self.assertRaisesRegex(ValueError,'private imports'):
            build.build()

    def test_no_legacy_database_or_user_metadata_in_export(self):
        with sqlite3.connect(self.root/'search.db') as db:
            db.execute('CREATE TABLE unrelated (memo)')
            db.execute("INSERT INTO unrelated VALUES('OwnerDraft')")
            db.execute("INSERT INTO page VALUES ('local-example',0,'OwnerDraft')")
            db.execute("UPDATE page SET body='OwnerDraft' WHERE book='123'")
        records=read_catalog(self.root)
        records[0]['headings']=['OwnerDraft']
        (self.root/'catalog.json').write_text(json.dumps(records))
        (self.root/'pd').write_text('123\nOwnerDraft\n')
        with patch.object(bundle.subprocess,'check_output',return_value=b''):
            bundle.bundle(Path('example.zip'))
        with ZipFile('example.zip') as z:
            for name in z.namelist():
                self.assertNotIn(b'OwnerDraft',z.read(name))
            Path('clean.db').write_bytes(z.read('Thoth/library/local/search.db'))
        with closing(sqlite3.connect('clean.db')) as db:
            self.assertEqual(db.execute("SELECT book,part FROM page WHERE page MATCH 'specimen'").fetchall(),[('123',0)])

    def test_changed_pinned_credit_stops_before_mutating(self):
        Path('sources/editions.json').write_text(json.dumps(
            {'123':{'credits':{'translator':'From the title page'},'sha256':digest(self.source)}}))
        build.build()
        before=read_catalog(self.root)
        make_epub(self.source,'A newer edition. '*20)
        with self.assertRaisesRegex(ValueError,'title-page'):
            build.build()
        self.assertEqual(read_catalog(self.root),before)

    def test_actual_request_start_spacing(self):
        with patch.object(fetch,'next_start',0), patch.object(fetch,'stop') as stop, \
                patch.object(fetch.time,'monotonic',return_value=1):
            stop.wait.return_value=False
            self.assertTrue(fetch.wait_turn(1))
            self.assertTrue(fetch.wait_turn(1))
            stop.wait.assert_called_with(1)
            stop.wait.return_value=True
            self.assertFalse(fetch.wait_turn(1))


if __name__=='__main__':
    main()
