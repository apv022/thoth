"""Public guide and edition checks. No external requests or personal library."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import guides
from fetch import HELD
from library_sync import (LICENSED, ReviewedRedirect, fetch_book, licensed_pdf,
                          reviewed_catalog, sync_one, index_managed)
from seed_markdown import pages
from test_library_sync import make_epub


class GuideTests(unittest.TestCase):
    def test_only_indexed_markdown_can_ship(self):
        with TemporaryDirectory() as tmp, patch.object(guides,'DIRECTORY',Path(tmp)):
            folder=Path(tmp)
            (folder/'index.md').write_text('[Page](page.md) [Outside](../other.md) [No](file:///a)')
            (folder/'page.md').write_text('# Page')
            (folder/'unlisted.md').write_text('Unlisted')
            self.assertEqual(set(guides.guides()),{'index.md','page.md'})
            (folder/'index.md').write_text('[Symlink](alias.md)')
            (folder/'alias.md').symlink_to(folder/'unlisted.md')
            with self.assertRaises(ValueError):
                guides.guides()

    def test_no_local_metadata_in_guide_index(self):
        first=next(iter(LICENSED.values()))
        local={'local-example':dict(first,id='local-example'), first['id']:dict(first,source='file:///draft',title='Secret')}
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            self.assertEqual(guides.available_books(local,folder),[])
            (folder/(first['id']+'.pdf')).touch()
            output=guides.available_books(local,folder)
            self.assertEqual(output,[{k:first[k] for k in ('id','format','source','url')}])
            local[first['id']]['sha256']='0'*64
            local[first['id']]['source_sha256']=first['sha256']
            self.assertEqual(guides.available_books(local,folder),[])

    def test_reading_copies_match_source_graphs(self):
        public=guides.guides()
        for name,text in pages():
            self.assertEqual(public[name],text)


class AdmissionTests(unittest.TestCase):
    def test_no_external_overrides(self):
        with TemporaryDirectory() as tmp:
            index=Path(tmp)/'index.json'
            for record in LICENSED.values():
                self.assertTrue(licensed_pdf(record))
                for key,value in [('url','https://example.org/copy.pdf'),('rights','Public domain in the USA.'),
                                  ('license','https://example.org/'),('sha256','0'*64),('author','unverified')]:
                    altered=dict(record,**{key:value})
                    index.write_text(json.dumps([altered]))
                    self.assertFalse(reviewed_catalog(index))
                    with self.assertRaises(ValueError):
                        fetch_book(altered,Path(tmp)/'file.pdf')
            for record in HELD.values():
                old=dict(record,rights='Public domain in the USA.',url='https://archive.org/download/test/test.pdf')
                old.pop('hold')
                for item in (old,dict(old,id='renamed'),dict(old,sha256='0'*64)):
                    index.write_text(json.dumps([item]))
                    self.assertFalse(reviewed_catalog(index))
                    with self.assertRaises(ValueError):
                        sync_one(Path(tmp),item,lambda *_:self.fail('unexpected download'))

    def test_exact_release_hop(self):
        url=LICENSED['ccn5-v5.0.1']['url']
        redirect=ReviewedRedirect(True,url)
        target='https://release-assets.githubusercontent.com/github-production-release-asset/133419862/1234-abcd?example'
        self.assertTrue(redirect.allowed(url,target))
        self.assertFalse(redirect.allowed(target,target))
        self.assertFalse(redirect.allowed(url,target.replace('https','http')))
        self.assertFalse(redirect.allowed(url,target.replace('133419862','123')))
        self.assertFalse(redirect.allowed(url,target.replace('.com/','.com.example.org/')))
        self.assertFalse(ReviewedRedirect(True,'https://example.org/book').allowed('https://example.org/book',target))

    def test_credits_are_bound_to_reviewed_bytes(self):
        from library_sync import digest
        with TemporaryDirectory() as tmp:
            path=Path(tmp)/'123.epub'
            make_epub(path,'text '*40)
            row=dict(id='123',format='epub',title='Reviewed fixture',author='Fixture Author',translator='Translator',language='en',
                     tags=[['Test','Test']],title_page_credits=['translator'],sha256=digest(path))
            meta,_=index_managed(row,path)
            self.assertEqual(meta['translator'],'Translator')
            with self.assertRaises(ValueError):
                index_managed(dict(row,sha256='0'*64),path)
            with self.assertRaises(ValueError):
                index_managed(dict(row,title_page_credits=['author']),path)


if __name__=='__main__':
    unittest.main()
