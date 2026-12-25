from pathlib import Path
import hashlib, json, itertools, subprocess, time, threading, concurrent.futures, zipfile, re
from xml.etree import ElementTree as ET
base=Path('library/local')
books=base/'books'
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
    return f'https://gutenberg.pglaf.org/cache/epub/{i}/pg{i}.epub'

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
def acquire(i,scan=None):
    if stop.is_set(): return
    tmp=books/f'{i}.part'
    try:
        res=subprocess.run(['curl','-sSL','--max-time','300' if scan else '70','--max-filesize','500000000' if scan else '80000000','-w','%{http_code}',scan['url'] if scan else url(i),'-o',tmp],stdout=subprocess.PIPE)
        if res.stdout==b'429': stop.set()
        if res.returncode or res.stdout!=b'200': raise ValueError(res.stdout)
        if scan:
            if hashlib.sha256(tmp.read_bytes()).hexdigest()!=scan['sha256']:
                raise ValueError('Scan changed, review edition again')
            subprocess.run(['pdfinfo',tmp],stdout=subprocess.DEVNULL,check=True)
            tmp.replace(books/f'{i}.pdf')
        else:
            with zipfile.ZipFile(tmp) as z:
                package(z,i)
                if z.testzip(): raise ValueError('Bad CRC')
            tmp.replace(books/f'{i}.epub')
        print(i,'ok',flush=True)
    except Exception as e:
        tmp.unlink(missing_ok=True)
        print(i,repr(e),flush=True)

if __name__=='__main__':
    books.mkdir(parents=True,exist_ok=True)
    pd=set((base/'pd').read_text().split())
    scans=json.loads(Path('sources/scans.json').read_text())
    available={s['id'] for s in scans}
    with concurrent.futures.ThreadPoolExecutor(4) as pool:
        for i in selections():
            if stop.is_set(): break
            if i in pd and 'math'+i not in available and not (books/f'{i}.epub').exists():
                pool.submit(acquire,i)
                time.sleep(1)
    for scan in scans:
        if stop.is_set(): break
        if not (books/(scan['id']+'.pdf')).exists():
            acquire(scan['id'],scan)
            time.sleep(5)
