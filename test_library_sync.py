"""Offline tests for incremental source acquisition and private imports."""
import hashlib
import sys
import json
import os
from pathlib import Path
import shutil
import sqlite3
import tempfile
import threading
import time
from urllib.error import HTTPError
import zipfile

from library_sync import acquire, digest, import_private, initialize, read_catalog, sync_one, permitted_url
from private_book_import import import_bundle
from test_reader_themes import fixture_pdf
from thoth import choose_library, install_shell, selection, sync


def make_epub(path,text,title='Reviewed fixture',edition='123'):
    with zipfile.ZipFile(path,'w') as z:
        z.writestr('mimetype','application/epub+zip',compress_type=zipfile.ZIP_STORED)
        z.writestr('META-INF/container.xml','''<container xmlns="urn:oasis:names:tc:opendocument:xmlns:container"><rootfiles><rootfile full-path="content.opf"/></rootfiles></container>''')
        z.writestr('content.opf',f'''<package xmlns="http://www.idpf.org/2007/opf">
<metadata xmlns:dc="http://purl.org/dc/elements/1.1/"><dc:title>{title}</dc:title><dc:creator>Fixture Author</dc:creator>
<dc:language>en</dc:language><dc:date>1900-01-01</dc:date><dc:identifier>https://www.gutenberg.org/ebooks/{edition}</dc:identifier>
<dc:rights>Public domain in the USA.</dc:rights></metadata><manifest><item id="one" href="first.xhtml"/></manifest>
<spine><itemref idref="one"/></spine></package>''')
        z.writestr('first.xhtml','<html><head></head><body><h1>Chapter one</h1><p>'+text+'</p></body></html>')


def check():
    assert permitted_url('https://digital.blb-karlsruhe.de/blbihd/download/pdf/4533143',True)
    assert not permitted_url('https://digital.blb-karlsruhe.de/blbihd/download/pdf/4533143')
    assert not permitted_url('https://digital.blb-karlsruhe.de/unreviewed',True)
    assert not permitted_url('https://digital.blb-karlsruhe.de.evil.invalid/blbihd/download/pdf/4533143',True)
    assert not permitted_url('https://user@digital.blb-karlsruhe.de/blbihd/download/pdf/4533143',True)
    with tempfile.TemporaryDirectory() as temp:
        tmp=Path(temp)
        sol_dir=tmp/'sol'
        root,portable=choose_library(sol_dir)
        assert root==sol_dir/'appdata/thoth/managed' and portable
        initialize(root)
        assert choose_library(sol_dir)==(root,True)
        old_sol=tmp/'old-sol'
        old=old_sol/'appdata/thoth/v1.0.0'
        initialize(old)
        assert choose_library(old_sol)==(old,True)
        selected_sol=tmp/'selected-sol'
        selected=selected_sol/'appdata/thoth/selected'
        initialize(selected)
        assert choose_library(selected_sol)==(selected,True)
        direct_sol=tmp/'direct-sol'; marker=direct_sol/'apps/thoth/library-root'
        marker.parent.mkdir(parents=True)
        marker.write_text(str(old))
        assert choose_library(direct_sol)==(old,False)
        # Re-stage with a fake Sol CLI, while checking its actual install entry
        # point and not touching a real Sol profile.
        fake=tmp/'fakebin';fake.mkdir()
        executable=fake/'sol'
        executable.write_text('#!'+sys.executable+'\nimport json,pathlib,os,sys\nassert sys.argv[1:3]==["app","install"]\np=pathlib.Path(sys.argv[3]); assert json.loads((p/"app.json").read_text())["paired_ui"] is True\nout=pathlib.Path(os.environ["SOL_DIR"]); out.mkdir(parents=True,exist_ok=True); (out/"staged").write_text((p/"library-root").read_text() if (p/"library-root").exists() else "portable")\n')
        executable.chmod(0o700)
        path=os.environ['PATH'];os.environ['PATH']=str(fake)+os.pathsep+path
        try:
            install_shell(sol_dir,root,True)
            assert (sol_dir/'staged').read_text()=='portable'
            install_shell(direct_sol,old,False)
            assert (direct_sol/'staged').read_text()==str(old)
        finally:
            os.environ['PATH']=path

        first=tmp/'first.epub';second=tmp/'second.epub'
        make_epub(first,'Original verified section. '*12)
        make_epub(second,'Updated verified section. '*12)
        row=dict(id='123',format='epub',title='Reviewed fixture',author='Fixture Author',
                 translator='',language='en',sha256=digest(first),
                 rights='Public domain in the USA.',tags=[['Test','Fixture']])
        index=tmp/'catalog.json'
        index.write_text(json.dumps([row]))
        calls=[]
        def fetch_first(r,path):
            calls.append(r['id']);shutil.copyfile(first,path)
        assert sync(root,index,fetch_first,pause=lambda _:None)=={'downloaded':1}
        assert sync(root,index,fetch_first,pause=lambda _:None)=={'cached':1}
        # Shelf-only updates must not touch other editions. A nonmatching shelf fails safely.
        assert sync(root,index,fetch_first,pause=lambda _:None,shelf='fixture')=={'cached':1}
        assert sync(root,index,fetch_first,editions=['123','123'])=={'cached':1}
        for scope in (dict(shelf=''),dict(editions=[]),dict(editions=['123','missing']),
                      dict(editions=['123'],shelf='fixture')):
            try:
                sync(root,index,fetch_first,**scope)
                raise AssertionError('invalid selection unexpectedly succeeded')
            except SystemExit:
                pass
        assert list(selection(editions=['tarel-tupke','55264']))==['tarel-tupke','55264']
        try:
            selection(editions=['55264','sepheryezirahboo0000revd'])
            raise AssertionError('held selection unexpectedly succeeded')
        except SystemExit as exc:
            assert 'held' in str(exc)
        try:
            sync(root,index,fetch_first,pause=lambda _:None,shelf='Sikh')
            raise AssertionError('unmatched shelf unexpectedly succeeded')
        except SystemExit as exc:
            assert 'No reviewed editions' in str(exc)
        assert calls==['123']
        # Metadata-only shelf additions must be visible without downloading a
        # previously verified ebook or replacing its bytes.
        row['tags']=[['Test','Fixture'],['Psychology','Foundations']]
        index.write_text(json.dumps([row]))
        assert sync(root,index,fetch_first,pause=lambda _:None,shelf='Psychology')=={'indexed':1}
        assert next(b for b in read_catalog(root) if b['id']=='123')['tags']==row['tags']
        assert digest(root/'books/123.epub')==digest(first)
        assert sync(root,index,fetch_first,pause=lambda _:None,shelf='Psychology')=={'cached':1}
        row['edition']='Original title page, corrected imprint'
        index.write_text(json.dumps([row]))
        assert sync(root,index,fetch_first,pause=lambda _:None)=={'indexed':1}
        assert next(b for b in read_catalog(root) if b['id']=='123')['edition']==row['edition']
        assert sync(root,index,fetch_first,pause=lambda _:None)=={'cached':1}
        assert calls==['123']
        # Imported owner-provided material remains local, and exact duplicates
        # are not added twice even when presented with a different filename.
        private=tmp/'private.epub';make_epub(private,'Owner provided original section. '*10,title='Owner fixture',edition='99')
        i,added=import_private(root,private,{'title':'Private fixture','author':'Owner','source':'local provenance'})
        assert i.startswith('local-') and added
        duplicate=tmp/'duplicate.epub';shutil.copyfile(private,duplicate)
        assert import_private(root,duplicate)==(i,False)
        assert next(b for b in read_catalog(root) if b['id']==i)['source']==''
        assert json.loads(index.read_text())==[row]
        # Updated source digest refreshes only that edition.
        row['sha256']=digest(second);index.write_text(json.dumps([row]))
        def fetch_second(r,path):
            calls.append(r['id']);shutil.copyfile(second,path)
        assert sync(root,index,fetch_second,pause=lambda _:None)=={'downloaded':1}
        assert sync(root,index,fetch_second,pause=lambda _:None)=={'cached':1}
        assert calls==['123','123'] and len(read_catalog(root))==2
        with sqlite3.connect(root/'search.db') as db:
            body=db.execute('SELECT body FROM page WHERE book=?',('123',)).fetchone()[0]
            assert 'Updated verified section' in body
            assert db.execute('SELECT count(*) FROM page WHERE book=?',(i,)).fetchone()[0]>0
        # An invalid source never replaces the previous verified edition.
        row['sha256']='0'*64
        def broken(r,path): path.write_bytes(b'not an EPUB')
        try:sync_one(root,row,broken);raise AssertionError('invalid accepted')
        except zipfile.BadZipFile:pass
        assert digest(root/'books/123.epub')==digest(second)
        # Individual portable acquisition uses the same managed source path.
        row['sha256']=digest(second);index.write_text(json.dumps([row]))
        d=tmp/'portable-data';d.mkdir()
        acquired=acquire(d,'123',index,fetch_second)
        assert acquired==d/'selected'
        assert acquire(d,'123',index,fetch_second)==acquired
        # Private bundle: verify all paths/digests, preserve original Markdown,
        # and import synthetic PDF without touching public metadata.
        pdf_bytes=fixture_pdf();original=b'Private original markdown\n'
        manifest={'schema':'thoth-private-import-v1',
                  'books':[{'path':'books/fixture.pdf','size':len(pdf_bytes),
                    'sha256':hashlib.sha256(pdf_bytes).hexdigest(),'metadata':{'title':'Private PDF'}}],
                  'sources':[{'path':'sources/original.md','size':len(original),
                    'sha256':hashlib.sha256(original).hexdigest()}]}
        bundle=tmp/'private.zip'
        with zipfile.ZipFile(bundle,'w') as z:
            z.writestr('manifest.json',json.dumps(manifest))
            z.writestr('books/fixture.pdf',pdf_bytes);z.writestr('sources/original.md',original)
        outcome=import_bundle(root,bundle)
        assert len(outcome)==1 and outcome[0][1]
        assert import_bundle(root,bundle)==[(outcome[0][0],False)]
        retained=list((root/'import-sources').glob('*-original.md'))
        assert len(retained)==1 and retained[0].read_bytes()==original
        invalid=tmp/'invalid.zip'
        with zipfile.ZipFile(invalid,'w') as z:
            z.writestr('manifest.json',json.dumps(manifest))
            z.writestr('books/fixture.pdf',b'corrupted');z.writestr('sources/original.md',original)
        try:import_bundle(root,invalid);raise AssertionError('invalid bundle accepted')
        except ValueError:pass
        assert len(read_catalog(root))==3
        print('Empty and existing Sol profiles, progressive incremental sync, private dedup/import/bundle and retained source tests passed')



def check_parallel():
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        source=root/'source';source.mkdir()
        index=source/'catalog.json'
        entries=[]
        files={}
        for i in range(201,205):
            book=source/f'{i}.epub'
            make_epub(book,'Parallel reviewed fixture. '*8,edition=str(i))
            files[str(i)]=book
            entries.append(dict(id=str(i),format='epub',title='Reviewed fixture',
                author='Fixture Author',translator='',language='en',sha256=digest(book),
                rights='Public domain in the USA.',tags=[['Test','Parallel']]))
        index.write_text(json.dumps(entries))
        starts=[]
        active=0
        peak=0
        guard=threading.Lock()

        def fetch(row,path):
            nonlocal active,peak
            with guard:
                starts.append(time.monotonic())
                active+=1
                peak=max(peak,active)
            try:
                time.sleep(1.2)
                shutil.copyfile(files[row['id']],path)
            finally:
                with guard:
                    active-=1

        lib=root/'library'
        assert sync(lib,index,fetch,workers=4)=={'downloaded':4}
        assert len(starts)==4 and 1<peak<=4
        assert all(b-a>=0.95 for a,b in zip(starts,starts[1:]))
        assert sync(lib,index,lambda *_: (_ for _ in ()).throw(AssertionError('unexpected refetch')),workers=4)=={'cached':4}
        assert len(read_catalog(lib))==4
        rate_calls=[]
        def rate_limited(row,path):
            rate_calls.append(row['id'])
            raise HTTPError('https://gutenberg.pglaf.org/',429,'Too Many Requests',{'Retry-After':'30'},None)
        assert sync(root/'limited',index,rate_limited,workers=4)=={'failed':1}
        assert len(rate_calls)==1 and len(read_catalog(root/'limited'))==0
        print('Parallel acquisition, pacing, cache reuse and 429 cancellation passed')


if __name__=='__main__':
    check()

    check_parallel()
