"""Build a portable manifest and incremental offline full-text index."""
import csv, json, sqlite3, hashlib, subprocess, re
from collections import Counter
from urllib.parse import unquote
from fetch import Path, ET, zipfile, base, books, package, selections, url

categories=dict(chinese='Philosophy', philosophy='Philosophy', economics='Economics & politics',
 labor='Economics & politics',esotericism='Esotericism',theosophy='Esotericism',
 folklore='Paganism & folklore',finnic='Paganism & folklore',religion='Religion',
 newton='Newton & science',sufi='Mysticism',mysticism='Mysticism',psychology='Psychology')

def epub(f):
    i=f.stem
    with zipfile.ZipFile(f) as z:
        root,folder=package(z,i)
        def fields(key,role=None):
            return '; '.join(e.text for e in root.findall('.//{*}'+key)
                if e.text and (not role or e.get('{http://www.idpf.org/2007/opf}role')==role))
        meta=dict(title=fields('title'),author=fields('creator'),translator=fields('contributor','trl'),
            language=fields('language'),date=root.findtext('.//{*}date'),edition='Project Gutenberg #'+i,
            source='https://www.gutenberg.org/ebooks/'+i,rights=fields('rights'),url=url(i))
        manifest={e.get('id'):str(folder/unquote(e.get('href'))) for e in root.findall('.//{*}item')}
        pages=[]
        meta["headings"]=[]
        for ref in root.findall('.//{*}itemref'):
            path=manifest[ref.get('idref')]
            body=ET.fromstring(z.read(path)).find('.//{*}body')
            content=' '.join(''.join(body.itertext()).split())
            heading=next((' '.join(''.join(e.itertext()).split()) for e in body.iter()
                          if e.tag.split('}')[-1] in ('h1','h2','h3','h4')), '')
            meta['headings'].append(heading[:80])
            pages.append((path,content))
        if len(''.join(t for _,t in pages if 'Project Gutenberg' not in t))<100 and sum(len(t) for _,t in pages)<5000:
            raise ValueError('Insufficient text')
        return meta,pages

def pdf(f):
    raw=subprocess.check_output(['pdftotext','-enc','UTF-8',str(f),'-'],stderr=subprocess.DEVNULL)
    return [(str(n+1),' '.join(s.split())) for n,s in enumerate(raw.decode().split('\f')[:-1])]

def build():
    db=sqlite3.connect(base/'search.db')
    db.executescript("""PRAGMA journal_mode=WAL;
    CREATE VIRTUAL TABLE IF NOT EXISTS page USING fts5(book UNINDEXED,part UNINDEXED,body);
    CREATE TABLE IF NOT EXISTS cache(id PRIMARY KEY,digest,data);""")
    catalog=[]; gaps=[]; seen=set()
    titles=dict(line.split('\t',1) for line in Path('sources/titles.tsv').read_text().splitlines())
    pd=set((base/'pd').read_text().split())
    with open('sources/gaps.tsv') as fh: gaps.extend(csv.reader(fh,delimiter='\t'))
    scans=json.loads(Path('sources/scans.json').read_text()) if Path('sources/scans.json').exists() else []
    candidates=selections()
    for s in scans: candidates[s['id']]=[(s['lane'],s['tradition'])]
    scanmap={s['id']:s for s in scans}
    for i,tags in candidates.items():
        if 'math'+i in scanmap: continue
        scan=scanmap.get(i)
        fmt='pdf' if scan else 'epub'
        f=books/(i+'.'+fmt)
        reason=None
        if not scan and i not in pd: reason='No explicit US public domain confirmation in feed'
        elif not f.exists(): reason='Pending download or retry'
        else:
            digest=hashlib.sha256(f.read_bytes()).hexdigest()
            if digest in seen: continue
            try:
                cached=db.execute('SELECT data FROM cache WHERE id=? AND digest=?',(i,digest)).fetchone()
                if cached and (scan or '"headings"' in cached[0]):
                    meta=json.loads(cached[0])
                else:
                    if scan:
                        if digest!=scan['sha256']: raise ValueError('PDF checksum mismatch')
                        meta,pages=scan.copy(),pdf(f)
                    else: meta,pages=epub(f)
                    if not pages: raise ValueError('Empty edition')
                    meta['parts']=[p for p,_ in pages]
                    with db:
                        if db.execute('SELECT 1 FROM cache WHERE id=?',(i,)).fetchone():
                            db.execute('DELETE FROM page WHERE book=?',(i,))
                        db.executemany('INSERT INTO page VALUES(?,?,?)',((i,n,t) for n,(_,t) in enumerate(pages)))
                        db.execute('REPLACE INTO cache VALUES(?,?,?)',(i,digest,json.dumps(meta)))
                if scan:
                    meta.update(scan)
                    if i.startswith('math') and i[4:] in candidates: tags=candidates[i[4:]]
                    if i in ('psychological_types','psychologyofdeme00junguoft'):
                        tags=[*tags,('psychology','Analytical psychology')]
                meta.update(id=i,format=fmt,sha256=digest,tags=[[categories[l],t] for l,t in tags])
                catalog.append(meta)
                seen.add(digest)
            except Exception as e:
                print(i,e,flush=True)
                reason='Validation failed: '+str(e)
        if reason:
            gaps.append([scan['title'] if scan else 'PG '+i+' • '+titles.get(i,tags[0][1]),
                scan['source'] if scan else 'https://www.gutenberg.org/ebooks/'+i,reason])
    active={b['id'] for b in catalog}
    with db:
        for (key,) in db.execute('SELECT id FROM cache').fetchall():
            if key not in active:
                db.execute('DELETE FROM cache WHERE id=?',(key,))
                db.execute('DELETE FROM page WHERE book=?',(key,))
    db.close()
    # Show a reading edition before a related scan in the default view.
    catalog.sort(key=lambda m:m['format']!='epub')
    for file,data in [('library/local/catalog.json',catalog),('catalog.json',[{k:v for k,v in m.items() if k not in ('parts','headings')} for m in catalog])]:
        tmp=Path(file+'.tmp')
        tmp.write_text('[\n'+',\n'.join(json.dumps(entry,ensure_ascii=False,separators=(',',':')) for entry in data)+'\n]\n')
        tmp.replace(file)
    with open('queue.tsv','w') as out:
        writer=csv.writer(out,delimiter='\t',lineterminator='\n')
        writer.writerow(['Title or ID','Source','Reason'])
        writer.writerows(gaps)
    print(len(catalog),Counter(b['format'] for b in catalog),Counter(c for b in catalog for c in set(t[0] for t in b['tags'])),len(gaps),'queued')

if __name__=='__main__': build()
