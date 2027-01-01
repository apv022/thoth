"""Rights-reviewed, checksummed managed sources and private user imports.

The source catalog is metadata only. Cached/downloaded books, text indexes and
user-imported metadata live in a caller-selected private local directory.
"""
import hashlib
from contextlib import contextmanager
import fcntl
import json
import os
from pathlib import Path
import posixpath
import re
import shutil
import sqlite3
import tempfile
import urllib.parse
import urllib.request
from xml.etree import ElementTree as ET
import zipfile

from build import epub, pdf
from fetch import on_hold, shell_records, url as gutenberg_url

MAX_EPUB = 80_000_000
MAX_PDF = 500_000_000
MAX_UNPACKED = 250_000_000
PG_HOSTS = {'www.gutenberg.org', 'gutenberg.org', 'gutenberg.pglaf.org'}
RIGHTS = 'Public domain in the USA.'
LICENSES = {
    # Includes status marks as well as licenses. Each applies to one
    # independently reviewed edition in the shell's source ledger.
    'https://commons.wikimedia.org/wiki/Template:PD-US': RIGHTS,
    'https://creativecommons.org/publicdomain/mark/1.0/': 'Public Domain Mark 1.0',
    'https://creativecommons.org/licenses/by/4.0/': 'CC BY 4.0',
    'https://creativecommons.org/licenses/by-sa/4.0/': 'CC BY-SA 4.0',
    'https://creativecommons.org/licenses/by-sa/3.0/': 'CC BY-SA 3.0',
    'https://gcc.gnu.org/onlinedocs/gcc/GNU-Free-Documentation-License.html': 'GNU FDL 1.2 or later',
}


LICENSED = {b['id']:b for b in shell_records('licensed')}


def licensed_pdf(row):
    """An exact reviewed file and license, never a blanket publisher grant."""
    record = LICENSED.get(row.get('id'))
    if not record or row.get('format') != 'pdf':
        return False
    license_name = LICENSES.get(record.get('license'))
    return bool(license_name and record['rights'].startswith(license_name)
                and record['url'].startswith('https://')
                and all(row.get(key) == value for key, value in record.items()))


def digest(path):
    with path.open('rb') as stream:
        return hashlib.file_digest(stream,'sha256').hexdigest()


def valid_id(i):
    return isinstance(i,str) and bool(re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9._-]{0,99}',i))


def reviewed_catalog(index=Path('catalog.json')):
    rows = json.loads(index.read_text()) if index.is_file() else []

    def eligible(b):
        if on_hold(b):
            return False
        if b['id'] in LICENSED or 'license' in b:
            return licensed_pdf(b)
        if b.get('format')=='epub':
            return b.get('rights')==RIGHTS and re.fullmatch(r'[0-9]{1,8}', b['id'])
        return (b.get('format')=='pdf' and isinstance(b.get('rights'),str)
                and b['rights'].lower().startswith(('public domain in the usa.', 'us public domain'))
                and permitted_url(b.get('url',''),True))

    return {b['id']:b for b in rows if isinstance(b,dict) and valid_id(b.get('id'))
            and isinstance(b.get('sha256'),str) and re.fullmatch(r'[a-f0-9]{64}',b['sha256'])
            and eligible(b)}


def offerings(index=Path('catalog.json')):
    return {i:b for i,b in reviewed_catalog(index).items() if b['format']=='epub'}


def read_catalog(root):
    path = root/'catalog.json'
    return json.loads(path.read_text()) if path.is_file() else []


def active_library(data):
    # Keep the legacy full import and selective caches in place. A CLI install
    # adopts whichever library is already active rather than starting over.
    for name in ('v1.0.0','managed','selected'):
        root=data/name
        if (root/'catalog.json').is_file():
            return root
    return None


def initialize(root):
    root.mkdir(parents=True, exist_ok=True)
    (root/'books').mkdir(exist_ok=True)
    if not (root/'catalog.json').is_file():
        (root/'catalog.json').write_text('[]\n')
    with sqlite3.connect(root/'search.db',timeout=30) as db:
        db.executescript('PRAGMA journal_mode=WAL; CREATE VIRTUAL TABLE IF NOT EXISTS page USING fts5(book UNINDEXED,part UNINDEXED,body);')


def permitted_url(url, archive=False):
    try:
        p = urllib.parse.urlsplit(url)
        host = p.hostname or ''
        return (p.scheme == 'https' and (host in PG_HOSTS or
                (archive and (host=='archive.org' or host.endswith('.archive.org') or
                 (host=='digital.blb-karlsruhe.de' and bool(re.fullmatch(r'/blbihd/download/pdf/[0-9]+',p.path))))))
                and p.username is None and p.password is None and p.port in (None,443))
    except (ValueError,TypeError):
        return False


class ReviewedRedirect(urllib.request.HTTPRedirectHandler):
    def __init__(self,archive,pinned=None):
        self.archive=archive
        self.pinned=pinned

    def allowed(self,source,target):
        if not self.pinned:
            return permitted_url(target,self.archive)
        # One approved project uses GitHub's signed release storage. Accept
        # only the first hop for the pinned version, project and digest.
        if source!='https://github.com/compcogneuro/book/releases/download/v5.0.1/ccnbook_ed5.pdf' or source!=self.pinned:
            return False
        p=urllib.parse.urlsplit(target)
        return (p.scheme=='https' and p.netloc=='release-assets.githubusercontent.com'
                and re.fullmatch(r'/github-production-release-asset/133419862/[0-9a-f-]+',p.path) is not None)

    def redirect_request(self, req, fp, code, msg, headers, newurl):
        if not self.allowed(req.full_url,newurl):
            raise ValueError('Unapproved download redirect')
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def fetch_book(row,path):
    if on_hold(row):
        raise ValueError('Edition on hold for rights review')
    pdf_format = row['format']=='pdf'
    max_size = MAX_PDF if pdf_format else MAX_EPUB
    url = row['url'] if pdf_format else gutenberg_url(row['id'])
    licensed = licensed_pdf(row)
    if (row['id'] in LICENSED or 'license' in row) and not licensed:
        raise ValueError('Unreviewed licensed edition')
    if not licensed and not permitted_url(url,pdf_format):
        raise ValueError('Unapproved download origin')
    redirects = ReviewedRedirect(pdf_format,url if licensed else None)
    opener = urllib.request.build_opener(redirects)
    req = urllib.request.Request(url,headers={'User-Agent':'Thoth offline reader'})
    with opener.open(req,timeout=45) as response,path.open('xb') as dst:
        if response.geturl()!=url and not redirects.allowed(url,response.geturl()):
            raise ValueError('Unapproved download origin')
        if int(response.headers.get('Content-Length') or 0)>max_size:
            raise ValueError('Edition exceeds size limit')
        count=0
        while True:
            chunk=response.read(1024*1024)
            if not chunk:
                break
            count+=len(chunk)
            if count>max_size:
                raise ValueError('Edition exceeds size limit')
            dst.write(chunk)


def check_epub(file):
    if file.stat().st_size>MAX_EPUB:
        raise ValueError('Edition exceeds size limit')
    with zipfile.ZipFile(file) as z:
        members=z.infolist()
        if len(members)>10000 or sum(m.file_size for m in members)>MAX_UNPACKED:
            raise ValueError('EPUB exceeds safe unpacked size')
        if z.testzip() is not None:
            raise ValueError('Damaged EPUB')


def norm(s):
    return ' '.join((s or '').split()).casefold()


def index_managed(row,file):
    actual=digest(file)
    if (row['id'] in LICENSED or 'license' in row) and not licensed_pdf(row):
        raise ValueError('Unreviewed licensed edition')
    if row['format']=='pdf':
        if file.stat().st_size>MAX_PDF or actual!=row['sha256']:
            raise ValueError('PDF checksum does not match the reviewed scan')
        pages=pdf(file)
        meta=dict(row)
    else:
        check_epub(file)
        # build.epub checks the explicit source rights and exact Gutenberg ID.
        meta,pages=epub(file)
        if meta['rights']!=RIGHTS:
            raise ValueError('Edition rights not verified')
        # Some title pages supply a credit missing from the package. These
        # exceptions pin the *bytes*, as well as checking the recorded omission.
        for field in row.get('title_page_credits',[]):
            if field not in ('author','translator') or meta[field] or actual!=row['sha256']:
                raise ValueError('Changed edition with supplemental title-page credits')
            meta[field]=row[field]
        for field in ('title','author','translator','language'):
            if norm(meta.get(field))!=norm(row.get(field)):
                raise ValueError('Edition metadata changed; review its source first')
        meta.update(tags=row['tags'],edition=row.get('edition',meta['edition']))
        if row.get('related'):
            meta['related']=row['related']
    if not pages:
        raise ValueError('No readable sections')
    # A regenerated Gutenberg EPUB may differ in bytes while its ID, rights
    # and exact identifying metadata remain the same. Record both hashes.
    meta.update(id=row['id'],format=row['format'],sha256=actual,source_sha256=row['sha256'],
                parts=[p for p,_ in pages])
    return meta,pages


def write_index(root,meta,pages,file):
    catalog=read_catalog(root)
    target=root/'books'/(meta['id']+'.'+meta['format'])
    catalog_path=root/'catalog.json'
    old_catalog=catalog_path.read_bytes()
    updated=[b for b in catalog if b['id']!=meta['id']]+[meta]
    # A failed acquisition never replaces a prior good file. Keep an original
    # copy and the old catalog until the database transaction commits.
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        backup=Path(tmp)/'previous'
        scratch=Path(tmp)/'catalog.json'
        scratch.write_text(json.dumps(updated,ensure_ascii=False))
        replaced=False
        catalog_replaced=False
        if target.exists() and file.resolve()!=target.resolve():
            try:
                os.link(target,backup)
            except OSError:
                shutil.copy2(target,backup)
        db=sqlite3.connect(root/'search.db',timeout=30)
        try:
            db.execute('BEGIN IMMEDIATE')
            # build.py caches the digest of the book that supplied each set
            # of pages. An incremental sync replaces that set independently.
            if db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='cache'").fetchone():
                db.execute('DELETE FROM cache WHERE id=?',(meta['id'],))
            db.execute('DELETE FROM page WHERE book=?',(meta['id'],))
            db.executemany('INSERT INTO page VALUES(?,?,?)',((meta['id'],n,t) for n,(_,t) in enumerate(pages)))
            if file.resolve()!=target.resolve():
                os.replace(file,target)
                replaced=True
            scratch.replace(catalog_path)
            catalog_replaced=True
            db.commit()
        except Exception:
            db.rollback()
            if replaced and backup.is_file():
                os.replace(backup,target)
            if catalog_replaced:
                scratch.write_bytes(old_catalog)
                scratch.replace(catalog_path)
            raise
        finally:
            db.close()


@contextmanager
def library_lock(root):
    root.mkdir(parents=True,exist_ok=True)
    with (root/'.thoth.lock').open('a') as lock:
        fcntl.flock(lock,fcntl.LOCK_EX)
        yield


def sync_one(root,row,fetcher=fetch_book):
    """Return 'cached', 'indexed' or 'downloaded'; do not redownload good files."""
    with library_lock(root):
        return _sync_one(root,row,fetcher)


def _sync_one(root,row,fetcher):
    if on_hold(row):
        raise ValueError('Edition on hold for rights review')
    initialize(root)
    old=next((b for b in read_catalog(root) if b['id']==row['id']),None)
    target=root/'books'/(row['id']+'.'+row['format'])
    if target.is_file():
        actual=digest(target)
        if (old and old.get('sha256')==actual and
            (actual==row['sha256'] or old.get('source_sha256')==row['sha256'])):
            with sqlite3.connect(root/'search.db',timeout=30) as db:
                count=db.execute('SELECT count(*) FROM page WHERE book=?',(row['id'],)).fetchone()[0]
            # An imprint or title correction can leave both the digest and
            # the shelf unchanged. Re-index that local copy without fetching.
            fields=('tags','rights','title','author','translator','language')
            # Minimal EPUB manifests let build.epub supply the default imprint.
            if 'edition' in row:
                fields+=('edition',)
            if row['format']=='pdf':
                fields+=('date','source','license','evidence')
            if count==len(old.get('parts',[])) and count>0 and all(old.get(k)==row.get(k) for k in fields):
                return 'cached'
            meta,pages=index_managed(row,target)
            write_index(root,meta,pages,target)
            return 'indexed'
        if actual==row['sha256']:
            meta,pages=index_managed(row,target)
            write_index(root,meta,pages,target)
            return 'indexed'
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        file=Path(tmp)/(row['id']+'.'+row['format'])
        fetcher(row,file)
        meta,pages=index_managed(row,file)
        write_index(root,meta,pages,file)
    return 'downloaded'


def acquire(data,i,index=Path('catalog.json'),fetcher=fetch_book):
    if not isinstance(i,str) or not re.fullmatch(r'[0-9]{1,8}',i):
        raise ValueError('Invalid edition ID')
    row=offerings(index).get(i)
    if row is None:
        raise ValueError('Edition is not in the approved EPUB catalog')
    root=active_library(data) or data/'selected'
    sync_one(root,row,fetcher)
    return root


def member_path(folder,name):
    path=posixpath.normpath(posixpath.join(folder,urllib.parse.unquote(name)))
    if path.startswith(('/', '../')) or path in ('..','.'):
        raise ValueError('Invalid EPUB member')
    return path


def private_epub(file):
    check_epub(file)
    with zipfile.ZipFile(file) as z:
        if z.read('mimetype')!=b'application/epub+zip':
            raise ValueError('Invalid EPUB mimetype')
        container=ET.fromstring(z.read('META-INF/container.xml'))
        name=container.find('.//{*}rootfile').get('full-path')
        root=ET.fromstring(z.read(member_path('',name)))
        folder=posixpath.dirname(name)
        manifest={e.get('id'):member_path(folder,e.get('href')) for e in root.findall('.//{*}item')}
        pages=[];headings=[]
        for ref in root.findall('.//{*}itemref'):
            path=manifest[ref.get('idref')]
            body=ET.fromstring(z.read(path)).find('.//{*}body')
            if body is None:
                continue
            text=' '.join(''.join(body.itertext()).split())
            heading=next((' '.join(''.join(e.itertext()).split()) for e in body.iter()
                          if e.tag.split('}')[-1] in ('h1','h2','h3','h4')), '')
            pages.append((path,text));headings.append(heading[:80])
        def fields(key):
            return '; '.join(e.text for e in root.findall('.//{*}'+key) if e.text)
        meta=dict(title=fields('title') or file.stem,author=fields('creator'),translator='',
                  language=fields('language') or 'und',date=fields('date')[:10],headings=headings)
        return meta,pages


def import_private(root,source,metadata=None):
    """Copy an owner-provided book locally; never add it to public source metadata."""
    with library_lock(root):
        return _import_private(root,source,metadata)


def _import_private(root,source,metadata):
    source=source.resolve(strict=True)
    if not source.is_file() or source.suffix.lower() not in ('.epub','.pdf'):
        raise ValueError('Only local EPUB/PDF files can be imported')
    fmt=source.suffix.lower()[1:]
    if source.stat().st_size>(MAX_PDF if fmt=='pdf' else MAX_EPUB):
        raise ValueError('Book exceeds size limit')
    initialize(root)
    sha=digest(source)
    for b in read_catalog(root):
        target=root/'books'/(b['id']+'.'+b['format'])
        if b.get('sha256')==sha and target.is_file() and digest(target)==sha:
            return b['id'],False
    i='local-'+sha
    with tempfile.TemporaryDirectory(dir=root) as tmp:
        file=Path(tmp)/(i+'.'+fmt)
        shutil.copyfile(source,file)
        if digest(file)!=sha:
            raise ValueError('Source changed during copy')
        if fmt=='epub':
            meta,pages=private_epub(file)
        else:
            meta=dict(title=source.stem,author='',translator='',language='und',date='')
            pages=pdf(file)
        if not pages:
            raise ValueError('No readable sections')
        if meta['title']==file.stem:
            meta['title']=source.stem
        meta.update(id=i,format=fmt,sha256=sha,source='',edition='Private local copy',
                    rights='User-provided private copy; not part of the public catalog.',
                    tags=[['Private library','Imported books']],parts=[p for p,_ in pages])
        if metadata is not None:
            if not isinstance(metadata,dict):
                raise ValueError('Private metadata must be an object')
            for field in ('title','author','translator','edition','date'):
                value=metadata.get(field)
                if isinstance(value,str) and value.strip():
                    meta[field]=value[:1000]
            language=metadata.get('language')
            if isinstance(language,str) and re.fullmatch(r'[a-zA-Z]{2,8}(?:-[A-Za-z0-9]{1,8})*',language):
                meta['language']=language
            tags=metadata.get('tags')
            if isinstance(tags,list):
                clean=[[p[0][:200],p[1][:200]] for p in tags[:50] if isinstance(p,list) and len(p)==2 and all(isinstance(s,str) and s.strip() for s in p)]
                if clean:
                    meta['tags']=clean
            if isinstance(metadata.get('source'),str):
                meta['private_provenance']=metadata['source'][:4000]
        write_index(root,meta,pages,file)
    return i,True
