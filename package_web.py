"""Build the same small source ZIP for offline transfer and the web source link."""
import argparse
import hashlib
import io
from pathlib import Path
import zipfile

ROOT = Path(__file__).resolve().parent
NAME = 'bibliotheca-solis-web'
# No directory walks, user configuration, environment, test books or profiles.
FILES = (
    'LICENSE', 'WEB.md', 'ADAPTERS.md', 'SOURCE_COVERAGE.md', 'PEERS.md', 'BIBLIOTHECA.md',
    'package_web.py', 'solis_web.py', 'bibliography.py', 'selected_catalogs.py',
    'catalog_sources.py', 'peer_catalog.py', 'solis_nostr.py', 'requirements-discovery.txt',
    'index.html', 'app.js', 'style.css', 'peers.js', 'public.js', 'public.css', 'local-cache.js',
    'sol/icon.svg', 'atalanta-1617.jpg', 'epub-theme.css',
    'samples/open-catalog.json', 'samples/node.json', 'samples/provider.json',
)


def build():
    files = {}
    for name in FILES:
        path = ROOT/name
        if path.resolve() != path or not path.is_file() or path.stat().st_size > 512*1024:
            raise ValueError('Missing, linked or oversized web source: '+name)
        files[name] = path.read_bytes()
    files['README.md'] = files['WEB.md']
    files['SHA256SUMS'] = ''.join(
        f'{hashlib.sha256(data).hexdigest()}  {name}\n'
        for name, data in sorted(files.items())).encode()
    output = io.BytesIO()
    with zipfile.ZipFile(output, 'w') as archive:
        for name, data in sorted(files.items()):
            item = zipfile.ZipInfo(f'{NAME}/{name}')
            item.create_system = 3
            item.external_attr = 0o100644 << 16
            archive.writestr(item, data, compress_type=zipfile.ZIP_DEFLATED, compresslevel=9)
    return output.getvalue()


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('output', type=Path)
    args = parser.parse_args()
    data = build()
    with args.output.open('xb') as stream:
        stream.write(data)
    print(hashlib.sha256(data).hexdigest(), args.output, len(data), 'bytes')
