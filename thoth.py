#!/usr/bin/env python3
"""Install, refresh or privately import Thoth editions on your Sol host."""
import argparse
from collections import Counter
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError

from install_sol import stage
from library_sync import active_library, initialize, import_private, read_catalog, reviewed_catalog, sync_one

SOURCE = Path(__file__).resolve().parent


def default_sol():
    if os.environ.get('SOL_DIR'):
        return Path(os.environ['SOL_DIR']).expanduser()
    if sys.platform=='darwin':
        return Path.home()/'Library/Application Support/Sol'
    return Path.home()/'.local/share/sol'


def choose_library(sol_dir):
    # Older direct installations record their absolute library path. Preserve
    # that path; portable installs already use Sol's private appdata directory.
    marker=sol_dir/'apps/thoth/library-root'
    if marker.is_file():
        target=Path(marker.read_text().strip())
        if not target.is_absolute() or not (target/'catalog.json').is_file():
            raise SystemExit('Existing Thoth library path is unavailable; restore it before updating.')
        return target,False
    data=sol_dir/'appdata/thoth'
    return active_library(data) or data/'managed',True


def install_shell(sol_dir,root,portable):
    initialize(root)
    with tempfile.TemporaryDirectory() as tmp:
        stage(Path(tmp),portable=portable,library=root)
        subprocess.run(['sol','app','install',tmp],check=True,env=dict(os.environ,SOL_DIR=str(sol_dir)))
    print('Thoth is installed. Open it in Sol Apps; verified books appear as they are cached.',flush=True)


def sync(root,index=SOURCE/'catalog.json',fetcher=None,pause=time.sleep,shelf=None):
    rows=reviewed_catalog(index)
    if shelf:
        wanted=shelf.strip().casefold()
        if not wanted:
            raise SystemExit('Shelf must not be empty.')
        rows={i:row for i,row in rows.items() if any(wanted in str(tag).casefold() for pair in row.get('tags',[]) for tag in pair)}
        if not rows:
            raise SystemExit('No reviewed editions on that shelf.')
    if not rows:
        raise SystemExit('Reviewed source catalog is missing or empty.')
    counts=Counter()
    errors=[]
    for n,row in enumerate(rows.values(),1):
        try:
            result=sync_one(root,row,fetcher) if fetcher is not None else sync_one(root,row)
            counts[result]+=1
            if result!='cached':
                print(f'{n}/{len(rows)} {result}: {row["title"]}',flush=True)
            if result=='downloaded':
                pause(1)
        except Exception as exc:
            counts['failed']+=1
            errors.append((row['id'],type(exc).__name__))
            print(f'{n}/{len(rows)} pending: {row["id"]} ({type(exc).__name__})',flush=True)
            if isinstance(exc,HTTPError) and exc.code==429:
                print('Source rate limit reached. Existing books are saved; run update later.',flush=True)
                break
            pause(1)
    print('Local library:',len(read_catalog(root)),'editions;',dict(counts),flush=True)
    if errors:
        print('Unfinished source editions remain pending; run update again. No verified books were removed.',flush=True)
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sol-dir',type=Path,default=default_sol(),
                        help='Host Sol profile (defaults to SOL_DIR or the normal platform path)')
    tasks=parser.add_subparsers(dest='task',required=True)
    for task in ('install','update'):
        p=tasks.add_parser(task,help='Install the reader and fetch only missing/changed reviewed editions')
        p.add_argument('--app-only',action='store_true',help='Stage the reader without acquiring the whole catalog')
        p.add_argument('--shelf',help='Acquire only matching catalog category/tradition (e.g. Sikh)')
    imp=tasks.add_parser('import',help='Import owner-provided private books; deduplicate by SHA-256')
    imp.add_argument('files',nargs='+',type=Path)
    bundle=tasks.add_parser('import-bundle',help='Import a checksummed private book bundle and preserve its originals')
    bundle.add_argument('file',type=Path)
    args=parser.parse_args()
    # Sol appdata and any private import are not repository artifacts.
    os.umask(0o077)
    root,portable=choose_library(args.sol_dir.expanduser().resolve())
    if args.task=='import':
        for source in args.files:
            i,added=import_private(root,source)
            print(('Imported' if added else 'Already in library'),source.name,i,flush=True)
        return
    if args.task=='import-bundle':
        from private_book_import import import_bundle
        outcomes=import_bundle(root,args.file)
        print('Imported',sum(added for _,added in outcomes),'new books;',sum(not added for _,added in outcomes),'already present',flush=True)
        return
    os.chdir(SOURCE)
    install_shell(args.sol_dir.expanduser().resolve(),root,portable)
    if not args.app_only:
        print('Acquiring reviewed sources. First full install may transfer several GB; later runs verify and reuse local copies. Check edition rights for your jurisdiction.',flush=True)
        sync(root,shelf=args.shelf)


if __name__=='__main__':
    main()
