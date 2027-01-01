"""Stage only the app shell. Sol copies this directory at installation."""
import json
from guides import guides
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile

root = Path(__file__).resolve().parent


def default_sol():
    if os.environ.get('SOL_DIR'):
        return Path(os.environ['SOL_DIR']).expanduser()
    if sys.platform=='darwin':
        return Path.home()/'Library/Application Support/Sol'
    return Path.home()/'.local/share/sol'


def managed_shell(sol_dir):
    """Don't replace an enrolled binary with a source checkout during a book sync."""
    manifest = sol_dir / 'apps/thoth/app.json'
    return manifest.exists() and bool(json.loads(manifest.read_text()).get('updates'))


def stage(folder, portable=False, library=None):
    library = Path(library).resolve() if library is not None else root / 'library/local'
    for name in ('catalog.json', 'search.db', 'books'):
        if not portable and not (library / name).exists():
            raise SystemExit('Extract the offline library first.')
    (folder/'studies').mkdir()
    for name, markdown in guides().items():
        (folder/'studies'/name).write_text(markdown, encoding='utf-8')
    (folder/'sources').mkdir()
    for name in ('licensed.json','works.json','held.json','editions.json'):
        shutil.copyfile(root/'sources'/name, folder/'sources'/name)
    for name in ('guides.py','guides.html','guides.css','guides.js','research.py','study.py','library_sync.py','build.py','board.js','study.html','study.css','study.js','app.js','style.css','index.html','reader.py','covers.py','fetch.py','queue.tsv','catalog.json','LICENSE','epub-theme.css'):
        shutil.copyfile(root/name, folder/name)
    for name in ('app.json','icon.svg','ICON-LICENSE.txt'):
        shutil.copyfile(root/'sol'/name, folder/name)
    if portable:
        for name in ('library_data.py','setup_host.py','setup.css','setup.js'):
            shutil.copyfile(root/'sol'/name, folder/name)
    else:
        (folder/'library-root').write_text(str(library))
    executable = folder/'thoth'
    executable.write_text('#!'+('/usr/bin/env python3' if portable else sys.executable)+'\n'+(root/'sol/host.py').read_text())
    executable.chmod(0o700)
    page = folder/'index.html'
    source=page.read_text()
    if portable:
        source=source.replace('<div id="sidebar-tools">','<div id="sidebar-tools"><a href="/library">Get books</a>')
    page.write_text(source.replace('<div id="sidebar-tools">', '<div id="sidebar-tools"><a id="home" hidden>← Sol</a>')
        .replace('<main id="main">', '<link rel="stylesheet" href="/_sol/theme.css"><main id="main">')
        .replace('<script src="/app.js"></script>', '''<script src="/app.js"></script>
<script src="/navigation.js"></script>'''))
    shutil.copyfile(root/'sol/navigation.js', folder/'navigation.js')

if __name__ == '__main__':
    if managed_shell(default_sol()):
        raise SystemExit('Thoth is managed by Sol. Use sol update --apps instead.')
    with tempfile.TemporaryDirectory() as tmp:
        stage(Path(tmp), portable=not (root/'library/local/catalog.json').is_file())
        subprocess.run(['sol','app','install',tmp],check=True)
