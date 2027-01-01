"""Offline consistency checks for a built library, including all book bytes."""
import csv,hashlib,json,sqlite3,zipfile,subprocess
from collections import Counter
from fetch import base,books,package,Path,selections,HELD,ILLUSTRATED
from build import epub

def verify():
    manifest=json.loads(Path('catalog.json').read_text())
    local=json.loads((base/'catalog.json').read_text())
    active={b['id'] for b in local}
    for b in manifest:
        if b.get('hold'): assert HELD.get(b['id'])==b,b['id']
    manifest=[b for b in manifest if not b.get('hold') or b['id'] in active]
    pd=set((base/'pd').read_text().split())
    db=sqlite3.connect(base/'search.db')
    assert db.execute('PRAGMA quick_check').fetchone()==('ok',)
    counts=dict(db.execute('SELECT book,count(*) FROM page GROUP BY book'))
    assert len(manifest)==len(local)==len({b['id'] for b in manifest})==len({b['sha256'] for b in manifest})
    assert {b['id'] for b in local}==set(counts)
    for b,entry in zip(manifest,local):
        i=b['id']
        entry.pop('headings',None)
        assert counts[i]==len(entry.pop('parts')) and entry==b,i
        assert all(b[k] for k in ['title','source','language','date','rights','edition','tags']),i
        assert 'translator' in b and 'author' in b,i
        f=books/(i+'.'+b['format'])
        with f.open('rb') as file: assert hashlib.file_digest(file,'sha256').hexdigest()==b['sha256'],i
        if b['format']=='epub':
            assert i in pd,i
            with zipfile.ZipFile(f) as z:
                package(z,i)
                assert z.testzip() is None,i
            if i in ILLUSTRATED: epub(f)
        else:
            subprocess.run(['pdfinfo',str(f)],check=True,stdout=subprocess.DEVNULL)
    with open('queue.tsv') as fh:
        queue=list(csv.reader(fh,delimiter='\t'))[1:]
        assert all(len(row)==3 and row[1].startswith('https://') for row in queue)
    print(len(manifest),'editions,',len(queue),'in queue,',sum(counts.values()),'indexed sections/pages')
    print(Counter(b['format'] for b in manifest))
    print(Counter(c for b in manifest for c in {t[0] for t in b['tags']}))
    print(Counter(lang for b in manifest for lang in b['language'].split('; ')))
    print(len({lang for b in manifest for lang in b['language'].split('; ')}),'language codes')
    print(len({t[1] for b in manifest for t in b['tags']}),'traditions or topics')

if __name__=='__main__': verify()
