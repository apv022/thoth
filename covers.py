"""Private, disposable cover artwork. Never follow a book's external links."""
from contextlib import closing
import hashlib
import io
import posixpath
import sqlite3
import subprocess
import threading
import time
from urllib.parse import urlsplit
from xml.etree import ElementTree as ET
import zipfile

from library_sync import member_path, valid_id

MAX_BYTES = 32 * 1024**2
MAX_ENTRIES = 256
slots = threading.BoundedSemaphore(2)


def member(archive, directory, href, limit):
    url = urlsplit(href)
    if url.scheme or url.netloc or url.path.startswith('/') or '\\' in url.path:
        raise ValueError('Only local EPUB images are supported')
    name = member_path(directory, url.path)
    entry = archive.getinfo(name)
    if entry.file_size > limit:
        raise ValueError('Oversized EPUB resource')
    return archive.read(entry)


def epub_image(path):
    with zipfile.ZipFile(path) as archive:
        container = ET.fromstring(member(archive, '', 'META-INF/container.xml', 65536))
        package = container.find('.//{*}rootfile')
        if package is None:
            return None
        opf = package.attrib['full-path']
        root = ET.fromstring(member(archive, '', opf, 1024**2))
        folder = posixpath.dirname(member_path('', opf))
        # EPUB 3 uses a manifest property. EPUB 2 names the image ID in metadata.
        items = root.findall('.//{*}manifest/{*}item')
        ids = {m.get('content') for m in root.findall('.//{*}meta')
               if m.get('name') == 'cover' and m.get('content')}
        candidates = [i for i in items if 'cover-image' in i.get('properties','').split()]
        candidates.extend(i for i in items if i.get('id') in ids)
        for item in candidates:
            if item.get('media-type') not in ('image/png','image/jpeg','image/webp'):
                continue
            raw = member(archive, folder, item.attrib['href'], 8 * 1024**2)
            if raw.startswith(b'\x89PNG\r\n\x1a\n'):
                mime = 'image/png'
            elif raw.startswith(b'\xff\xd8\xff'):
                mime = 'image/jpeg'
            elif raw.startswith(b'RIFF') and raw[8:12] == b'WEBP':
                mime = 'image/webp'
            else:
                continue
            try:
                from PIL import Image
            except ImportError:
                # Keep source-only installations usable without a decoder.
                return (mime, raw) if len(raw) <= 2 * 1024**2 else None
            try:
                decoded = Image.open(io.BytesIO(raw), formats=['JPEG','PNG','WEBP'])
            except Image.DecompressionBombError:
                return None
            with decoded as image:
                if image.width * image.height > 20000000:
                    return None
                image.thumbnail((256,384))
                out = io.BytesIO()
                image.convert('RGB').save(out, 'JPEG', quality=86)
                return 'image/jpeg', out.getvalue()


def extract(path, fmt):
    try:
        if fmt == 'epub':
            return epub_image(path)
        raw = subprocess.run(['pdftoppm','-f','1','-l','1','-singlefile','-scale-to','384',
                              '-png',str(path.resolve())], stdout=subprocess.PIPE,
                             stderr=subprocess.DEVNULL, timeout=10, check=True).stdout
        if raw.startswith(b'\x89PNG\r\n\x1a\n'):
            return 'image/png', raw
    except (OSError, ValueError, KeyError, RuntimeError, SyntaxError, zipfile.BadZipFile,
            subprocess.SubprocessError):
        return None


def cover(root, book, action=None):
    """Return (MIME, bytes) or None for typeset artwork. Refresh resets the override."""
    edition, fmt = book['id'], book['format']
    if not valid_id(edition) or fmt not in ('epub','pdf') or action not in (None,'refresh','type'):
        raise ValueError('Invalid edition or cover action')
    path = root/'books'/f'{edition}.{fmt}'
    if path.is_symlink() or not path.is_file():
        return None
    stat = path.stat()
    fingerprint = (edition,fmt,book.get('sha256'),stat.st_size,stat.st_mtime_ns)
    key = hashlib.sha256(repr(fingerprint).encode()).hexdigest()
    folder = root/'.thoth-covers'
    folder.mkdir(mode=0o700, exist_ok=True)
    database = folder/'covers.sqlite3'
    if folder.is_symlink() or database.is_symlink():
        raise ValueError('Invalid cover cache')
    with slots, closing(sqlite3.connect(database)) as db:
        db.executescript('''
          CREATE TABLE IF NOT EXISTS typeset(edition TEXT PRIMARY KEY);
          CREATE TABLE IF NOT EXISTS art(key TEXT PRIMARY KEY, used INTEGER, mime TEXT, data BLOB);
        ''')
        with db:
            if action:
                db.execute('DELETE FROM art WHERE key=?', (key,))
                if action == 'type':
                    db.execute('INSERT OR IGNORE INTO typeset VALUES(?)', (edition,))
                else:
                    db.execute('DELETE FROM typeset WHERE edition=?', (edition,))
            if db.execute('SELECT 1 FROM typeset WHERE edition=?', (edition,)).fetchone():
                return None
            cached = db.execute('SELECT mime,data FROM art WHERE key=?', (key,)).fetchone()
            if cached:
                db.execute('UPDATE art SET used=? WHERE key=?', (time.time_ns(),key))
                return cached if cached[0] else None
        result = extract(path, fmt)
        with db:
            db.execute('INSERT OR REPLACE INTO art VALUES(?,?,?,?)',
                       (key,time.time_ns(),*(result or ('',b''))))
            db.execute('''DELETE FROM art WHERE key IN (
                SELECT key FROM (SELECT key, row_number() OVER newest AS n,
                    sum(length(data)) OVER newest AS bytes FROM art
                    WINDOW newest AS (ORDER BY used DESC, key))
                WHERE n > ? OR bytes > ?)''', (MAX_ENTRIES,MAX_BYTES))
        return result
