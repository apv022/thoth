"""Offline public guides. Only the index and its explicit Markdown links ship."""
from pathlib import Path
import json
import re

DIRECTORY = Path(__file__).resolve().parent / 'studies'


def available_books(local, books):
    """Only return public citation fields, with a matching reviewed edition."""
    index = DIRECTORY.parent / 'catalog.json'
    if not index.is_file():
        return []
    matches = []
    for book in json.loads(index.read_text(encoding='utf-8')):
        row = local.get(book['id'])
        if not row or book.get('hold') or row.get('format') != book['format']:
            continue
        if row.get('sha256') != book['sha256'] and not (
                book['format'] == 'epub' and row.get('source_sha256') == book['sha256']):
            continue
        if not (books / (book['id'] + '.' + book['format'])).is_file():
            continue
        matches.append({k:book[k] for k in ('id','source','url','format')})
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
