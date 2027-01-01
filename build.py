"""Build a portable manifest and incremental offline full-text index."""
import csv, json, sqlite3, hashlib, subprocess, re, posixpath
from collections import Counter
from urllib.parse import unquote
from fetch import Path, ET, zipfile, base, books, package, selections, url, pdf_editions, HELD, ILLUSTRATED

categories=dict(chinese='Philosophy', philosophy='Philosophy', economics='Economics & politics',
 labor='Economics & politics',esotericism='Esotericism',theosophy='Esotericism',
 folklore='Paganism & folklore',finnic='Paganism & folklore',religion='Religion',
 newton='Newton & science',sufi='Mysticism',mysticism='Mysticism',psychology='Psychology',
 mathematics='Mathematics',science='Natural science',language='Language & ideas')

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
        if i in ILLUSTRATED:
            # Some generated "images" files contain only a cover and empty
            # placeholders. Require the reviewed plates and their in-text uses.
            used=set()
            images={manifest[e.get('id')] for e in root.findall('.//{*}item')
                    if e.get('media-type','').startswith('image/')}
            if len(images)<ILLUSTRATED[i] or any(not z.getinfo(name).file_size for name in images):
                raise ValueError('Incomplete illustrated edition')
        pages=[]
        meta["headings"]=[]
        for ref in root.findall('.//{*}itemref'):
            path=manifest[ref.get('idref')]
            body=ET.fromstring(z.read(path)).find('.//{*}body')
            if i in ILLUSTRATED:
                # EPUB 3 may use an SVG wrapper for the cover.
                refs=[img.get('src','') for img in body.findall('.//{*}img')]
                refs.extend(img.get('href') or img.get('{http://www.w3.org/1999/xlink}href','')
                            for img in body.findall('.//{http://www.w3.org/2000/svg}image'))
                for ref in refs:
                    src=unquote(ref.split('#',1)[0])
                    used.add(posixpath.normpath(posixpath.join(posixpath.dirname(path),src)))
            content=' '.join(''.join(body.itertext()).split())
            heading=next((' '.join(''.join(e.itertext()).split()) for e in body.iter()
                          if e.tag.split('}')[-1] in ('h1','h2','h3','h4')), '')
            meta['headings'].append(heading[:80])
            pages.append((path,content))
        if i in ILLUSTRATED and (used-images or len(used)<ILLUSTRATED[i]):
            raise ValueError('Missing illustration references')
        if len(''.join(t for _,t in pages if 'Project Gutenberg' not in t))<100 and sum(len(t) for _,t in pages)<5000:
            raise ValueError('Insufficient text')
        return meta,pages

def pdf(f):
    raw=subprocess.check_output(['pdftotext','-enc','UTF-8',str(f),'-'],stderr=subprocess.DEVNULL)
    return [(str(n+1),' '.join(s.split())) for n,s in enumerate(raw.decode().split('\f')[:-1])]

def build():
    # Source rebuilds replace the manifest. A personal library must never be
    # mistaken for staging data, even when the same books are on both lists.
    from library_sync import library_lock, read_catalog
    with library_lock(base):
        if any(b['id'].startswith('local-') for b in read_catalog(base)) or any(books.glob('local-*')):
            raise ValueError('Use a separate source build directory without private imports')
        notes=json.loads(Path('sources/editions.json').read_text())
        for i,note in notes.items():
            if not note.get('credits'): continue
            f=books/(i+'.epub')
            if f.is_file():
                with f.open('rb') as source:
                    if hashlib.file_digest(source,'sha256').hexdigest()!=note['sha256']:
                        raise ValueError(i+' changed. Recheck title-page credits before rebuilding.')
        _build(notes)


def _build(notes):
    db=sqlite3.connect(base/'search.db')
    db.executescript("""PRAGMA journal_mode=WAL;
    CREATE VIRTUAL TABLE IF NOT EXISTS page USING fts5(book UNINDEXED,part UNINDEXED,body);
    CREATE TABLE IF NOT EXISTS cache(id PRIMARY KEY,digest,data);""")
    catalog=[]; gaps=[]; seen=set()
    titles=dict(line.split('\t',1) for line in Path('sources/titles.tsv').read_text().splitlines())
    pd=set((base/'pd').read_text().split())
    with open('sources/gaps.tsv') as fh: gaps.extend(csv.reader(fh,delimiter='\t'))
    # An existing personal copy remains readable. Held records never enter
    # the download list, even when rebuilding a subset for the first time.
    scans=pdf_editions()+[b for i,b in HELD.items() if (books/(i+'.pdf')).is_file()]
    counts=dict(db.execute('SELECT book,count(*) FROM page GROUP BY book'))
    if any(key.startswith('local-') for key in counts):
        db.close()
        raise ValueError('Use a separate source build directory without private imports')
    candidates=selections()
    for s in scans: candidates[s['id']]=[(s['lane'],s['tradition'])]
    scanmap={s['id']:s for s in scans}
    for i,tags in candidates.items():
        if 'math'+i in scanmap: continue
        scan=scanmap.get(i)
        fmt='pdf' if scan else 'epub'
        f=books/(i+'.'+fmt)
        reason=None
        if (not scan or i.startswith('math') and i[4:].isdigit()) and i.removeprefix('math') not in pd:
            reason='No explicit US public domain confirmation in feed'
        elif not f.exists(): reason='Pending download or retry'
        else:
            digest=hashlib.sha256(f.read_bytes()).hexdigest()
            if digest in seen: continue
            try:
                if scan and digest!=scan['sha256']: raise ValueError('PDF checksum mismatch')
                cached=db.execute('SELECT data FROM cache WHERE id=? AND digest=?',(i,digest)).fetchone()
                if (cached and (scan or '"headings"' in cached[0])
                        and (i not in ILLUSTRATED or json.loads(cached[0]).get('url')==url(i))
                        and counts.get(i)==len(json.loads(cached[0])['parts'])):
                    meta=json.loads(cached[0])
                else:
                    if scan:
                        meta,pages=scan.copy(),pdf(f)
                    else: meta,pages=epub(f)
                    if not pages: raise ValueError('Empty edition')
                    meta['parts']=[p for p,_ in pages]
                    with db:
                        # A managed sync writes pages without a build cache.
                        db.execute('DELETE FROM page WHERE book=?',(i,))
                        db.executemany('INSERT INTO page VALUES(?,?,?)',((i,n,t) for n,(_,t) in enumerate(pages)))
                        db.execute('REPLACE INTO cache VALUES(?,?,?)',(i,digest,json.dumps(meta)))
                if scan:
                    meta=dict(scan,parts=meta['parts'])
                    if i.startswith('math') and i[4:] in candidates: tags=candidates[i[4:]]
                    if i in ('psychological_types','psychologyofdeme00junguoft'):
                        tags=[*tags,('psychology','Analytical psychology')]
                note=notes.get(i,{})
                # Keep editorial cross-listings and imprints when rebuilding from scratch.
                if note.get('edition'):
                    meta['edition']=note['edition']
                if note.get('credits'):
                    if digest!=note['sha256'] or any(meta.get(k) for k in note['credits']):
                        raise ValueError('Changed title-page credit. Recheck package and imprint.')
                    meta.update(note['credits'])
                    meta['title_page_credits']=list(note['credits'])
                labels=[[categories[l],t] for l,t in tags]
                preferred=note.get('tags',meta.get('tags',[]))
                meta.update(id=i,format=fmt,sha256=digest,tags=preferred+[t for t in labels if t not in preferred])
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
        cached_ids={row[0] for row in db.execute('SELECT id FROM cache')}
        for key in (cached_ids | counts.keys()) - active:
            db.execute('DELETE FROM cache WHERE id=?',(key,))
            db.execute('DELETE FROM page WHERE book=?',(key,))
    db.close()
    # Show a reading edition before a related scan in the default view.
    catalog.sort(key=lambda m:m['format']!='epub')
    public=[{k:v for k,v in m.items() if k not in ('parts','headings')} for m in catalog]
    public.extend(b for i,b in HELD.items() if i not in active)
    for file,data in [('library/local/catalog.json',catalog),('catalog.json',public)]:
        tmp=Path(file+'.tmp')
        tmp.write_text('[\n'+',\n'.join(json.dumps(entry,ensure_ascii=False,separators=(',',':')) for entry in data)+'\n]\n')
        tmp.replace(file)
    with open('queue.tsv','w') as out:
        writer=csv.writer(out,delimiter='\t',lineterminator='\n')
        writer.writerow(['Title or ID','Source','Reason'])
        writer.writerows(gaps)
    print(len(catalog),Counter(b['format'] for b in catalog),Counter(c for b in catalog for c in set(t[0] for t in b['tags'])),len(gaps),'queued')

if __name__=='__main__': build()
