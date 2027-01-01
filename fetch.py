from pathlib import Path
import hashlib, json, itertools, subprocess, time, threading, concurrent.futures, zipfile, re
from xml.etree import ElementTree as ET
from urllib.error import HTTPError
base=Path('library/local')
books=base/'books'

def shell_records(name):
    # Read policy from the installed reader, never from an imported library.
    path=Path(__file__).resolve().parent/'sources'/(name+'.json')
    return json.loads(path.read_text(encoding='utf-8')) if path.is_file() else []

HELD={b['id']:b for b in shell_records('held')}
HELD_DIGESTS={b['sha256'] for b in HELD.values()}
_editions=shell_records('editions') or {}
REPLACES={i:note['replaces'] for i,note in _editions.items() if note.get('replaces')}
ILLUSTRATED={i:note['images'] for i,note in _editions.items() if note.get('images')}
EPUB3={i for i in ILLUSTRATED if _editions[i].get('epub3')}

def on_hold(row):
    return row.get('hold') or row.get('id') in HELD or row.get('sha256') in HELD_DIGESTS

def pdf_editions():
    scans = []
    for name in ('scans', 'licensed'):
        path = Path('sources') / (name + '.json')
        if path.is_file():
            scans.extend(json.loads(path.read_text(encoding='utf-8')))
    return scans

def selections():
    lanes=[]
    banned=set(re.findall(r'gutenberg.org/ebooks/(\d+)',Path('sources/gaps.tsv').read_text()))
    for f in sorted(Path('sources').glob('*.tsv')):
        if f.stem in ('gaps','titles'): continue
        lanes.append([(i,f.stem,t) for i,t in (line.split('\t') for line in f.read_text().splitlines()) if i.isdigit() and i not in banned])
    result={}
    for row in itertools.zip_longest(*lanes):
        for item in filter(None,row):
            i,lane,t=item
            result.setdefault(i,[]).append((lane,t))
    return result

def url(i):
    suffix='-images-3' if i in EPUB3 else '-images' if i in ILLUSTRATED else ''
    return f'https://gutenberg.pglaf.org/cache/epub/{i}/pg{i}{suffix}.epub'

def package(z,i):
    if z.read('mimetype')!=b'application/epub+zip':
        raise ValueError('Invalid EPUB mimetype')
    name=ET.fromstring(z.read('META-INF/container.xml')).find('.//{*}rootfile').get('full-path')
    root=ET.fromstring(z.read(name))
    if root.findtext('.//{*}rights')!='Public domain in the USA.':
        raise ValueError('No explicit US public-domain declaration')
    if not root.findtext('.//{*}identifier').rstrip('/').endswith('/'+i):
        raise ValueError('Edition identifier mismatch')
    return root,Path(name).parent

stop=threading.Event()
gate=threading.Lock()
next_start=0.0


def wait_turn(interval):
    """Space request starts even when queued workers become free together."""
    global next_start
    with gate:
        if stop.wait(max(0,next_start-time.monotonic())):
            return False
        next_start=time.monotonic()+interval
        return True


def acquire(i,scan=None):
    if stop.is_set() or on_hold(scan or {'id':i}): return
    tmp=books/f'{i}.part'
    try:
        # Use the same size, origin and redirect checks as an installed reader.
        from library_sync import fetch_book, check_epub
        tmp.unlink(missing_ok=True)
        if not wait_turn(5 if scan else 1): return
        fetch_book(dict(scan,format='pdf') if scan else dict(id=i,format='epub'),tmp)
        if scan:
            if hashlib.sha256(tmp.read_bytes()).hexdigest()!=scan['sha256']:
                raise ValueError('Scan changed, review edition again')
            subprocess.run(['pdfinfo',tmp],stdout=subprocess.DEVNULL,check=True)
            tmp.replace(books/f'{i}.pdf')
        else:
            check_epub(tmp)
            if i in ILLUSTRATED:
                # A valid cover with empty illustrations must not become a
                # cache hit that prevents the next acquisition from retrying.
                from build import epub
                epub(tmp)
            else:
                with zipfile.ZipFile(tmp) as z:
                    package(z,i)
            tmp.replace(books/f'{i}.epub')
        print(i,'ok',flush=True)
    except Exception as e:
        if isinstance(e,HTTPError) and (e.code==429 or
                (e.code==503 and e.headers and e.headers.get('Retry-After'))):
            stop.set()
        tmp.unlink(missing_ok=True)
        print(i,repr(e),flush=True)

if __name__=='__main__':
    books.mkdir(parents=True,exist_ok=True)
    pd=set((base/'pd').read_text().split())
    scans=pdf_editions()
    available={s['id'] for s in scans}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for i in selections():
            if stop.is_set(): break
            if i in pd and 'math'+i not in available and not (books/f'{i}.epub').exists():
                pool.submit(acquire,i)
                stop.wait(1)
    for scan in scans:
        if stop.is_set(): break
        if scan['id'].startswith('math') and scan['id'][4:].isdigit() and scan['id'][4:] not in pd: continue
        if not (books/(scan['id']+'.pdf')).exists():
            acquire(scan['id'],scan)
