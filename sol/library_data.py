"""Provision only pinned data files in Sol's private app directory."""
import hashlib
from pathlib import Path
import shutil
import subprocess
import tempfile
import zipfile

VERSION = 'v1.0.0'
ARCHIVES = {
    'Thoth-reader.zip': 'dd524f801fef522dc25d4cc3caf3d4a1fc10d7702123f4d8b216b2cc9e3562f7',
    'Thoth-pages.zip': '0af516e8199ab43eca55a1a97c8c808b6df1c152253d31867830b28a631f1e6d',
}


def provision(data, source=None):
    """Import ZIPs or use the owner's gh CLI. Never run code from a ZIP."""
    dest = data / VERSION
    if dest.exists():
        return dest
    with tempfile.TemporaryDirectory(dir=data) as tmp:
        stage = Path(tmp) / 'library'
        stage.mkdir()
        for name, expected in ARCHIVES.items():
            if source:
                archive = source / name
            else:
                archive = Path(tmp) / name
                subprocess.run(['gh', 'release', 'download', VERSION, '--repo',
                                'apv022/Thoth', '--pattern', name, '--dir', tmp],
                               check=True, timeout=3600, stderr=subprocess.DEVNULL)
            with archive.open('rb') as f:
                if hashlib.file_digest(f, 'sha256').hexdigest() != expected:
                    raise ValueError('Unexpected checksum for ' + name)
            with zipfile.ZipFile(archive) as z:
                for member in z.namelist():
                    if not member.startswith('Thoth/library/local/'):
                        continue
                    path = member.removeprefix('Thoth/library/local/')
                    if path not in ('catalog.json', 'search.db') and not (
                        Path(path).parent == Path('books') and path.endswith(('.epub', '.pdf'))
                    ):
                        continue
                    output = stage / path
                    output.parent.mkdir(exist_ok=True)
                    with z.open(member) as src, output.open('xb') as dst:
                        shutil.copyfileobj(src, dst, 1024*1024)
            if not source:
                archive.unlink()
        stage.rename(dest)
    return dest
