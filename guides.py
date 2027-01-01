"""Offline public guides. Only the index and its explicit Markdown links ship."""
from collections import Counter
from functools import lru_cache
from pathlib import Path
import json
import re
import zipfile

DIRECTORY = Path(__file__).resolve().parent / 'studies'
PG_ANCHOR = re.compile(r'https://www\.gutenberg\.org/cache/epub/(\d+)/pg\1-images\.html#([a-zA-Z0-9_.:-]+)\)')


@lru_cache(maxsize=64)
def _sections(path, sha256, spine, anchors):
    """Map only cited IDs to sections of this particular Gutenberg build.

    The file digest is part of the cache key. Regenerated EPUBs can split the
    same passage at different locations. A missing or ambiguous ID falls back
    to the book, without guessing a page or disclosing the surrounding text.
    """
    locations = {}
    try:
        with zipfile.ZipFile(path) as archive:
            for number, member in enumerate(spine, 1):
                body = archive.read(member)
                for name in re.findall(rb'''\sid=["']([a-zA-Z0-9_.:-]+)["']''', body):
                    key = name.decode('ascii')
                    if key in anchors:
                        locations[key] = number if key not in locations else None
    except (OSError, KeyError, zipfile.BadZipFile):
        return {}
    return {k:v for k,v in locations.items() if v}


def public_catalog():
    index = DIRECTORY.parent / 'catalog.json'
    return json.loads(index.read_text(encoding='utf-8')) if index.is_file() else []


def same_edition(row,book):
    return row.get('format') == book['format'] and (
        row.get('sha256') == book['sha256'] or
        (book['format'] == 'epub' and row.get('source_sha256') == book['sha256']))


def available_books(local, books, pages=None):
    """Only return public citation fields, with a matching reviewed edition."""
    matches = []
    entries = public_catalog()
    sources = Counter(book['source'] for book in entries)
    cited = {}
    for text in (pages or {}).values():
        for number, anchor in PG_ANCHOR.findall(text):
            cited.setdefault(number,set()).add(anchor)
    for book in entries:
        row = local.get(book['id'])
        if not row or book.get('hold') or not same_edition(row,book):
            continue
        if not (books / (book['id'] + '.' + book['format'])).is_file():
            continue
        match = {k:book[k] for k in ('id','source','url','format')}
        # An archive record can contain multiple distinct witnesses. A single
        # cached witness does not make the archive-level citation unambiguous.
        if sources[book['source']] > 1:
            match['source'] = ''
        if book['id'] in cited and book['format'] == 'epub':
            match['sections'] = _sections(books / (book['id']+'.epub'), row['sha256'],
                                          tuple(row['parts']), frozenset(cited[book['id']]))
        matches.append(match)
    return matches


def guides():
    if DIRECTORY.is_symlink():
        raise ValueError('Invalid study directory')

    def read(name):
        path = DIRECTORY / name
        if path.is_symlink() or not path.is_file():
            raise ValueError('Missing or invalid study guide ' + name)
        return path.read_text(encoding='utf-8')

    index = read('index.md')
    names = re.findall(r'\]\(([a-z][a-z0-9-]*\.md)(?:#[^)]*)?\)', index)
    return {'index.md': index, **{name: read(name) for name in dict.fromkeys(names)}}
