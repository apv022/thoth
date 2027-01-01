#!/usr/bin/env python3
"""Install, refresh or privately import Thoth editions on your Sol host."""
import argparse
from collections import Counter
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import threading
import time
from urllib.error import HTTPError
from urllib.parse import urlsplit

from install_sol import default_sol, managed_shell, stage
from library_sync import active_library, initialize, import_private, read_catalog, reviewed_catalog, sync_one, fetch_book

SOURCE = Path(__file__).resolve().parent


def rate_limited(exc):
    return isinstance(exc,HTTPError) and (exc.code==429 or
        (exc.code==503 and exc.headers and exc.headers.get('Retry-After')))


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
    if managed_shell(sol_dir):
        print('Keeping the Sol-managed reader. Use sol update --apps for application updates.')
        return
    initialize(root)
    with tempfile.TemporaryDirectory() as tmp:
        stage(Path(tmp),portable=portable,library=root)
        subprocess.run(['sol','app','install',tmp],check=True,env=dict(os.environ,SOL_DIR=str(sol_dir)))
    print('Thoth is installed. Open it in Sol Apps; verified books appear as they are cached.',flush=True)


def selection(index=SOURCE/'catalog.json',shelf=None,editions=None):
    """Validate the whole request before installing or contacting any source."""
    rows=reviewed_catalog(index)
    if editions is not None:
        if shelf is not None or not editions:
            raise SystemExit('Choose one shelf or one or more edition IDs.')
        if any(i not in rows for i in editions):
            raise SystemExit('Unknown or held edition. Check the IDs in the reading path.')
        return {i:rows[i] for i in editions}
    if shelf is not None:
        wanted=shelf.strip().casefold()
        if not wanted:
            raise SystemExit('Shelf must not be empty.')
        rows={i:row for i,row in rows.items() if any(wanted in str(tag).casefold() for pair in row.get('tags',[]) for tag in pair)}
        if not rows:
            raise SystemExit('No reviewed editions on that shelf.')
    if not rows:
        raise SystemExit('Reviewed source catalog is missing or empty.')
    return rows


def sync(root,index=SOURCE/'catalog.json',fetcher=None,pause=time.sleep,shelf=None,workers=1,editions=None):
    rows=selection(index,shelf,editions)
    return sync_selected(root,rows,fetcher,pause,workers)


def sync_selected(root,rows,fetcher=None,pause=time.sleep,workers=1):
    if workers>1:
        return parallel_sync(root,rows,fetcher or fetch_book,workers)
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
            if rate_limited(exc):
                print('Source rate limit reached. Existing books are saved; run update later.',flush=True)
                break
            pause(1)
    print('Local library:',len(read_catalog(root)),'editions;',dict(counts),flush=True)
    if errors:
        print('Unfinished source editions remain pending; run update again. No verified books were removed.',flush=True)
    return counts



class NeedFetch(Exception):
    pass


class BatchStopped(Exception):
    pass


def parallel_sync(root,rows,fetcher,workers):
    """Stage independent requests concurrently; commit verified editions serially."""
    initialize(root)
    counts=Counter()
    errors=[]
    stopped=threading.Event()
    next_start={}
    gate=threading.Lock()

    def no_network(row,path):
        raise NeedFetch()

    def report(n,row,result):
        counts[result]+=1
        if result!='cached':
            print(f'{n}/{len(rows)} {result}: {row["title"]}',flush=True)

    def busted(n,row,exc):
        counts['failed']+=1
        errors.append(row['id'])
        print(f'{n}/{len(rows)} pending: {row["id"]} ({type(exc).__name__})',flush=True)
        if rate_limited(exc):
            stopped.set()
            retry=exc.headers.get('Retry-After','') if exc.headers else ''
            print('Source asked us to slow down. Existing books are saved; resume later.'+
                  (f' Retry-After: {retry}' if retry else ''),flush=True)

    def stage_request(row,path):
        # Project Gutenberg and Archive each get at least one second between
        # starts, even across workers; redirects stay in the reviewed families.
        family='gutenberg' if row['format']=='epub' or 'gutenberg' in row.get('url','') else 'archive'
        if row.get('license'):
            family=urlsplit(row['url']).hostname
        while not stopped.is_set():
            with gate:
                delay=next_start.get(family,0)-time.monotonic()
                if delay<=0:
                    next_start[family]=time.monotonic()+1
                    break
            if stopped.wait(delay):
                raise BatchStopped()
        if stopped.is_set():
            raise BatchStopped()
        try:
            fetcher(row,path)
        except HTTPError as exc:
            if rate_limited(exc):
                stopped.set()
            raise
        return path

    with tempfile.TemporaryDirectory(prefix='thoth-fetch-') as scratch:
        jobs=iter(enumerate(rows.values(),1))
        pending={}
        pool=ThreadPoolExecutor(max_workers=workers)
        try:
            while True:
                while not stopped.is_set() and len(pending)<workers:
                    try:
                        n,row=next(jobs)
                    except StopIteration:
                        break
                    try:
                        # Lock is held only for the local checksum/index check;
                        # missing files raise before a network request begins.
                        report(n,row,sync_one(root,row,no_network))
                    except NeedFetch:
                        dest=Path(scratch)/(row['id']+'.'+row['format'])
                        future=pool.submit(stage_request,row,dest)
                        pending[future]=(n,row)
                    except Exception as exc:
                        busted(n,row,exc)
                if not pending:
                    break
                finished,_=wait(pending,return_when=FIRST_COMPLETED)
                for future in finished:
                    n,row=pending.pop(future)
                    try:
                        path=future.result()
                        # Only the caller thread enters the transactional writer.
                        # sync_one rechecks the cache against concurrent invocations
                        # before adopting the staged file and verifies the checksum.
                        result=sync_one(root,row,lambda r,d:shutil.move(path,d))
                        report(n,row,result)
                    except BatchStopped:
                        pass
                    except Exception as exc:
                        busted(n,row,exc)
        except KeyboardInterrupt:
            stopped.set()
            print('Stopping new downloads. Completed verified books are retained.',flush=True)
            raise
        finally:
            stopped.set()
            pool.shutdown(wait=True,cancel_futures=True)
    print('Local library:',len(read_catalog(root)),'editions;',dict(counts),flush=True)
    if errors:
        print('Unfinished source editions remain pending; run update again. No verified books were removed.',flush=True)
    return counts


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--sol-dir',type=Path,default=default_sol(),
                        help='Host Sol profile (defaults to SOL_DIR or the normal platform path)')
    tasks=parser.add_subparsers(dest='task',required=True)
    artwork=tasks.add_parser('cover',help='Choose typography or refresh artwork from a local edition')
    artwork.add_argument('edition')
    artwork.add_argument('action',choices=['type','refresh'])
    study_task=tasks.add_parser('study',help='Manage local study work, imports and agent passes')
    study_task.add_argument('options',nargs=argparse.REMAINDER)
    for task in ('install','update'):
        p=tasks.add_parser(task,help='Install the reader and fetch only missing/changed reviewed editions')
        p.add_argument('--app-only',action='store_true',help='Stage the reader without acquiring the whole catalog')
        p.add_argument('--study',type=Path,help='Copy a validated local Wireframes checkout only with --app-only')
        p.add_argument('--study-drafts',action='store_true',help='Include unreviewed topics for local study')
        choice=p.add_mutually_exclusive_group()
        choice.add_argument('--shelf',help='Acquire only matching catalog category/tradition (e.g. Sikh)')
        choice.add_argument('--edition',action='append',metavar='ID',
                            help='Acquire an exact reviewed edition from a study path (repeatable)')
        p.add_argument('--workers',type=int,choices=range(1,5),default=4,
                       help='Simultaneous fetches (1–4; default 4; one transactional writer)')
    imp=tasks.add_parser('import',help='Import owner-provided private books; deduplicate by SHA-256')
    imp.add_argument('files',nargs='+',type=Path)
    bundle=tasks.add_parser('import-bundle',help='Import a checksummed private book bundle and preserve its originals')
    bundle.add_argument('file',type=Path)
    args=parser.parse_args()
    # Sol appdata and any private import are not repository artifacts.
    os.umask(0o077)
    root,portable=choose_library(args.sol_dir.expanduser().resolve())
    data=args.sol_dir.expanduser().resolve()/'appdata/thoth'
    if args.task=='cover':
        from covers import cover
        book=next((b for b in read_catalog(root) if b['id']==args.edition),None)
        if not book: raise SystemExit('Unknown local edition')
        artwork=cover(root,book,args.action)
        print('Local artwork' if artwork else 'Typographic cover')
        return
    if args.task=='study':
        import research
        try:
            return research.cli(data,root/'wireframes.json',args.options)
        except (ValueError,KeyError,TypeError,OSError,RecursionError) as exc:
            raise SystemExit(str(exc))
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
    if args.app_only and args.edition:
        parser.error('Choose --app-only or --edition')
    if args.study_drafts and not args.study:
        parser.error('--study-drafts requires --study')
    if args.study:
        if not args.app_only:
            parser.error('Use --app-only with --study to avoid acquiring books')
        import study, research
        source=args.study.expanduser()
        graph=study.read(source/study.NAME if source.is_dir() else source)
        result=research.transact(data,'import',dict(graph=graph,drafts=args.study_drafts),legacy=root/study.NAME)
        print('Study updated' if result['changed'] else 'Study unchanged')
    os.chdir(SOURCE)
    if not args.app_only:
        selected=selection(shelf=args.shelf,editions=args.edition)
    install_shell(args.sol_dir.expanduser().resolve(),root,portable)
    if not args.app_only:
        print('Acquiring reviewed sources. First full install may transfer several GB; later runs verify and reuse local copies. Check edition rights for your jurisdiction.',flush=True)
        try:
            sync_selected(root,selected,workers=args.workers)
        except KeyboardInterrupt:
            print('Update cancelled. Run it again to resume the verified library.',flush=True)
            return


if __name__=='__main__':
    main()
