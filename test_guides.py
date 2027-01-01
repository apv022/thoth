"""Public guide and edition checks. No external requests or personal library."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

import guides
from fetch import HELD, ILLUSTRATED, url
from build import epub
from library_sync import (LICENSED, ReviewedRedirect, fetch_book, licensed_pdf,
                          reviewed_catalog, sync_one, index_managed)
from seed_markdown import pages
from test_library_sync import make_epub


class GuideTests(unittest.TestCase):
    def test_audit_passages_matches_the_reader(self):
        from audit import audit_passages
        copies=[dict(id='scan',format='pdf',url='https://example.org/a(2).pdf'),
                dict(id='123',format='epub',sections={'fig2':3})]
        local={'scan':dict(parts=['1','2'])}
        def audit(page,anchor):
            pages={'guide.md':f'[Scan](https://example.org/a%282%29.pdf#page={page}) '
                   f'[Plate](https://www.gutenberg.org/cache/epub/123/pg123-images.html#{anchor}) '
                   '[Another scan](https://example.org/other.pdf#page=9)'}
            return audit_passages(pages,copies,local)
        self.assertEqual(audit(2,'fig2'),(1,1))
        for page in (0,'02',3):
            with self.assertRaisesRegex(ValueError,'invalid PDF page'):
                audit(page,'fig2')
        with self.assertRaisesRegex(ValueError,'missing or ambiguous'):
            audit(2,'fig3')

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

    def test_imprint_overlay_matches_old_values_and_leaves_files_intact(self):
        import reader
        with TemporaryDirectory() as tmp, patch.object(reader,'base',Path(tmp)):
            source=Path(tmp)/'catalog.json'
            for i,prior in reader.REPLACES.items():
                current=reader.corrections[i]
                previous=dict(current,**prior,parts=['p'],headings=['h'])
                source.write_text(json.dumps([previous]))
                loaded=reader.load_catalog()[i]
                for key in prior:
                    self.assertEqual(loaded[key],current[key])
                self.assertEqual(loaded['parts'],['p'])
                self.assertEqual(json.loads(source.read_text()),[previous])
                source.write_text(json.dumps([dict(previous,sha256='a'*64)]))
                for key in prior:
                    self.assertEqual(reader.load_catalog()[i][key],prior[key])
                field=next(iter(prior))
                previous[field]='Local annotation'
                source.write_text(json.dumps([previous]))
                self.assertEqual(reader.load_catalog()[i][field],'Local annotation')

    def test_one_cached_witness_does_not_identify_a_collection(self):
        archive = 'https://archive.org/details/gurpartapSurajRaas1_9'
        records = [b for b in reviewed_catalog().values() if b['source']==archive]
        self.assertGreater(len(records),1)
        item = records[0]
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            (folder/(item['id']+'.pdf')).touch()
            matches=guides.available_books({item['id']:item},folder)
            self.assertEqual(matches[0]['source'],'')
            self.assertEqual(matches[0]['url'],item['url'])

    def test_only_public_unique_anchors_identify_local_sections(self):
        row=reviewed_catalog()['55264']
        url='https://www.gutenberg.org/cache/epub/55264/pg55264-images.html#'
        public={'shape.md':' '.join('[Fig]('+url+i+')' for i in ('fig362','twice','absent'))}
        with TemporaryDirectory() as tmp:
            folder=Path(tmp)
            with zipfile.ZipFile(folder/'55264.epub','w') as z:
                z.writestr('a','<p id="twice"></p><p id="uncited"></p>')
                z.writestr('b',"<p id='fig362'></p><p id='twice'></p>")
            def sections(local):
                return guides.available_books({'55264':local},folder,public)[0]['sections']
            self.assertEqual(sections(dict(row,parts=['a','b'])),{'fig362':2})
            self.assertEqual(sections(dict(row,parts=['b','a'],source_sha256=row['sha256'],
                                           sha256='b'*64)),{'fig362':1})


class AdmissionTests(unittest.TestCase):
    def test_plates_are_part_of_the_reviewed_edition(self):
        self.assertTrue(url('17001').endswith('pg17001-images.epub'))
        self.assertTrue(url('55264').endswith('pg55264-images-3.epub'))
        self.assertTrue(url('123').endswith('pg123.epub'))
        with TemporaryDirectory() as tmp, patch.dict(ILLUSTRATED,{'123':3}):
            path=Path(tmp)/'123.epub'
            make_epub(path,'text '*40)
            with self.assertRaisesRegex(ValueError,'Incomplete illustrated'):
                epub(path)
            with zipfile.ZipFile(path) as z:
                files={k:z.read(k) for k in z.namelist()}
            manifest = ''.join(f'<item id="i{n}" href="{n}.png" media-type="image/png"/>' for n in range(3))
            files['content.opf']=files['content.opf'].replace(b'</manifest>',manifest.encode()+b'</manifest>')
            def write(images):
                with zipfile.ZipFile(path,'w') as z:
                    for key,data in files.items():
                        z.writestr(key,data.replace(b'</body>',images+b'</body>'))
                    for n in range(3):
                        z.writestr(f'{n}.png',b'fixture')
            write(b'<img src="0.png"/>')
            with self.assertRaisesRegex(ValueError,'illustration references'):
                epub(path)
            write(b'<img src="0.png"/><img src="1.png"/>')
            with self.assertRaisesRegex(ValueError,'illustration references'):
                epub(path)
            write(b'<img src="0.png"/><img src="1.png"/>'
                  b'<svg xmlns="http://www.w3.org/2000/svg" xmlns:xlink="http://www.w3.org/1999/xlink">'
                  b'<image xlink:href="2.png"/></svg>')
            self.assertTrue(epub(path)[1])
            write(b'<img src="0.png"/><img src="1.png"/><img src="absent.png"/>')
            with self.assertRaisesRegex(ValueError,'illustration references'):
                epub(path)
            write(b'<img src="0.png"/><img src="1.png"/><img src="2.png"/>')
            self.assertTrue(epub(path)[1])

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
