"""Package a verified local collection. Run after build.py and verify.py."""
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory
import zipfile

from fetch import on_hold
from library_sync import digest, index_managed, library_lock, reviewed_catalog

ROOT=Path('library/local')


def fresh_index(folder, records):
    """Regenerate from verified bytes. Even deleted rows may survive in a host DB."""
    catalog=[]
    pg=set()
    with closing(sqlite3.connect(folder/'search.db')) as db, db:
        db.execute('CREATE VIRTUAL TABLE page USING fts5(book UNINDEXED,part UNINDEXED,body)')
        for row in records:
            i=row['id']
            path=ROOT/'books'/(i+'.'+row['format'])
            meta,pages=index_managed(row,path)
            if meta['sha256']!=row['sha256']:
                raise ValueError('Rebuild after reviewing a changed book')
            item=dict(row,parts=meta['parts'])
            if 'headings' in meta:
                item['headings']=meta['headings']
            catalog.append(item)
            db.executemany('INSERT INTO page VALUES(?,?,?)',((i,n,t) for n,(_,t) in enumerate(pages)))
            if row['source'].startswith('https://www.gutenberg.org/ebooks/'):
                pg.add(i.removeprefix('math'))
    if not pg.issubset((ROOT/'pd').read_text().split()):
        raise ValueError('Missing public-domain eligibility record')
    (folder/'catalog.json').write_text(json.dumps(catalog,ensure_ascii=False)+'\n')
    (folder/'pd').write_text('\n'.join(sorted(pg))+'\n')


def bundle(dest, pdfs=False):
    with library_lock(ROOT), TemporaryDirectory(dir=dest.parent) as tmp:
        folder=Path(tmp)
        records=json.loads(Path('catalog.json').read_text())
        local=json.loads((ROOT/'catalog.json').read_text())
        if any(on_hold(b) or b['id'].startswith('local-') for b in local):
            raise ValueError('Use a fresh build without personal or held books.')
        records=[b for b in records if not on_hold(b)]
        eligible=reviewed_catalog()
        if (len(eligible)!=len(records) or len(records)!=len(local)
                or {(b['id'],b['sha256']) for b in records}!={(b['id'],b['sha256']) for b in local}):
            raise ValueError('The local library differs from the reviewed manifest')
        if not pdfs:
            fresh_index(folder, records)
        files=subprocess.check_output(['git','ls-files','-z']).decode().split('\0')
        archive_path=folder/'archive.zip'
        with zipfile.ZipFile(archive_path,'x',allowZip64=True) as archive:
            if not pdfs:
                for name in filter(None,files):
                    path=Path(name)
                    if path.is_symlink() or 'library' in path.parts or path.suffix in ('.pdf','.epub','.db','.sqlite','.sqlite3'):
                        raise ValueError('Unexpected book, library, database or symlink in source tree')
                    archive.write(path,'Thoth/'+name,compress_type=zipfile.ZIP_DEFLATED,compresslevel=1)
                for name in ('catalog.json','pd','search.db'):
                    archive.write(folder/name,'Thoth/'+str(ROOT/name),compress_type=zipfile.ZIP_DEFLATED,compresslevel=1)
            for row in records:
                if (row['format']=='pdf')!=pdfs: continue
                path=ROOT/'books'/(row['id']+'.'+row['format'])
                if path.is_symlink() or digest(path)!=row['sha256']:
                    raise ValueError('Unverified book file')
                archive.write(path,'Thoth/'+str(path),compress_type=zipfile.ZIP_STORED)
        if archive_path.stat().st_size>=2**31: raise ValueError('Exceeds the GitHub release asset size limit')
        with zipfile.ZipFile(archive_path) as archive:
            if archive.testzip() is not None: raise ValueError('Damaged ZIP')
        os.link(archive_path,dest)  # Publish a complete file without replacing a prior export.
    sha=digest(dest)
    dest.with_suffix('.zip.sha256').write_text(f'{sha}  {dest.name}\n')
    print(dest,dest.stat().st_size,sha)


if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    bundle(folder/'Thoth-reader.zip')
    bundle(folder/'Thoth-pages.zip',pdfs=True)
