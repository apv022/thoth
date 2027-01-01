"""Read-only checks for a public Thoth catalog and its portable reading guides.

Run from the source root. Optional byte checks read only known public editions,
never import a book or expose local paths, search terms or user-generated text.
"""
from argparse import ArgumentParser
from collections import Counter
import csv
import hashlib
import json
from pathlib import Path
import re
import sqlite3
import subprocess
import tarfile
import unicodedata
from urllib.parse import unquote, urlsplit

from build import categories, epub
from fetch import HELD, ILLUSTRATED, pdf_editions, selections, url
from guides import guides, DIRECTORY, PG_ANCHOR, available_books
from library_sync import RIGHTS, LICENSED, digest, reviewed_catalog
from seed_markdown import pages as draft_pages

SHA = re.compile('[a-f0-9]{64}')
LINK = re.compile(r'\[([^\]\n]+)\]\(((?:[^()\s]|\([^()\s]*\))+)\)')
PG = re.compile(r'(?:math)?(\d+)')


def check(value, label):
    if not value:
        raise ValueError(label)


def read(path):
    return json.loads(Path(path).read_text(encoding='utf-8'))


def https(link):
    parsed = urlsplit(link)
    return parsed.scheme == 'https' and parsed.hostname and not (parsed.username or parsed.password)


def stats(rows, groups):
    ids = {r['id'] for r in rows}
    collapsed = sum(max(0, len(ids.intersection(g))-1) for g in groups.values())
    tags = {tuple(t) for r in rows for t in r['tags']}
    return dict(work_groups=len(ids)-collapsed, editions=len(ids),
                categories=len({k for k, _ in tags}), topics=len({t for _, t in tags}),
                shelf_paths=len(tags), languages=len({c for r in rows for c in r['language'].split('; ')}),
                **Counter(r['format'] for r in rows))


def audit_catalog(rows, notes, groups):
    index = {b['id']:b for b in rows}
    eligible = reviewed_catalog()
    check(set(index) == eligible.keys() | HELD.keys() and not eligible.keys() & HELD.keys(), 'eligibility')
    check(len(rows) == len(index) == len({b['sha256'] for b in rows}), 'duplicate ID or file')
    check(len(eligible) == len({b['url'] for b in eligible.values()}), 'duplicate download')
    check(notes.keys() <= index.keys(), 'unknown editorial ID')
    check(all(name and len(ids) >= 2 for name,ids in groups.items()), 'empty work or singleton group')
    work = {i:name for name,ids in groups.items() for i in ids}
    check(len(work) == sum(map(len, groups.values())) and work.keys() <= index.keys(), 'work membership')
    scans = pdf_editions()
    pdfs = {s['id']:s for s in scans}
    check(len(pdfs) == len(scans), 'duplicate PDF record')
    check(set(pdfs) == {i for i,b in eligible.items() if b['format']=='pdf'}, 'PDF log')
    lanes = selections()
    titles = dict(csv.reader(Path('sources/titles.tsv').read_text().splitlines(),delimiter='\t'))
    queue = list(csv.reader(Path('queue.tsv').read_text().splitlines(),delimiter='\t'))[1:]
    gaps = list(csv.reader(Path('sources/gaps.tsv').read_text().splitlines(),delimiter='\t'))
    check(all(len(row)==3 and row[0] and https(row[1]) and row[2] for row in queue), 'queue schema')
    check(set(map(tuple,gaps)) <= set(map(tuple,queue)), 'missing lead')
    pending = {m[1] for name,_,_ in queue if (m:=re.match(r'PG (\d+) ',name))}
    pg_ids = {m[1] for i in index if (m:=PG.fullmatch(i))}
    check(set(lanes) == pg_ids | pending and not pg_ids & pending, 'pending or missing lanes')
    check(set(lanes) <= titles.keys(), 'missing title in source log')
    signatures = set()
    for i,b in index.items():
        check(all(b.get(k) for k in ['title','date','language','edition','source','rights','tags']), i)
        check(set(('author','translator')) <= b.keys() and https(b['source']), i+' credits/source')
        check(not i.startswith('local-') and SHA.fullmatch(b['sha256']), i+' digest or private ID')
        check(len(b['tags'])==len(set(map(tuple,b['tags']))) and
              all(k in categories.values() and t.strip() for k,t in b['tags']), i+' taxonomy')
        signature=tuple(' '.join(b[k].casefold().split()) for k in ('title','author','language','translator','edition'))
        check(signature not in signatures, i+' duplicate edition')
        signatures.add(signature)
        if i in HELD:
            check(b==HELD[i] and b['hold'] and not b['url'] and b['evidence'], i+' hold')
            continue
        if b.get('related'):
            check(i in work and work[i]==work.get(b['related']), i+' cross-reference')
        if b['format']=='pdf':
            source=pdfs[i]
            check(all(b.get(k)==v for k,v in source.items()), i+' PDF source')
            check([categories[source['lane']],source['tradition']] in b['tags'], i+' PDF shelf')
            if i in LICENSED:
                check(https(b['license']) and b['evidence'],i+' terms')
        else:
            check(b['rights']==RIGHTS and b['url']==url(i),i+' PG source')
        if m:=PG.fullmatch(i):
            check(b['source']=='https://www.gutenberg.org/ebooks/'+m[1], i+' PG ID')
            tags = [[categories[lane],t] for lane,t in lanes[m[1]]]
            check(all(t in b['tags'] for t in tags), i+' source shelves')
        note=notes.get(i,{})
        if 'replaces' in note:
            check(note['replaces'] and all(k in ('title','edition','date') and v!=b[k]
                                          for k,v in note['replaces'].items()), i+' corrected fields')
        for key in ('edition','tags'):
            if key in note: check(note[key]==b[key], i+' editorial '+key)
        if 'rdf_sha256' in note:
            check(SHA.fullmatch(note['rdf_sha256']) and note['reviewed'] and note['contributors']
                  and note['bytes']>0 and note['parts']>0, i+' provenance')
        if 'images' in note or 'epub3' in note:
            check('rdf_sha256' in note and b['format']=='epub' and
                  isinstance(note.get('images'),int) and note['images']>=2 and
                  isinstance(note.get('epub3',False),bool), i+' image record')
        if 'credits' in note or 'title_page_credits' in b:
            check(note['sha256']==b['sha256'] and note['evidence'] and
                  list(note['credits'])==b['title_page_credits'] and
                  all(k in ('author','translator') and v and b[k]==v for k,v in note['credits'].items()),
                  i+' supplementary credits')
    print('Eligible', len(eligible), 'held',len(HELD),'queue',len(queue),'pinned license or status records',len(LICENSED),
          'illustrated EPUBs',len(ILLUSTRATED))
    return index


def slug(text):
    return ''.join(c for c in text.lower() if c in ' -_' or
                   unicodedata.category(c)[0] in 'LNM').replace(' ','-')


def audit_guides(index,required):
    public = guides()
    check(set(public)=={p.name for p in DIRECTORY.glob('*.md')}, 'unlisted guide')
    for name,content in draft_pages():
        check(public.get(name)==content, name+' differs from public draft')
    for path in ('seeds/core-study.json','seeds/psychology.json'):
        check(all(not s['catalog'] or s['catalog'] in index for s in read(path)['sources']), path+' source ID')
    headings={k:{slug(t) for t in re.findall(r'^#{1,3} (.+)$',s,re.M)} for k,s in public.items()}
    local, external, refs, listed = 0,set(),set(),set()
    for file,source in public.items():
        check(source.startswith('# ') and len(re.findall('^# ',source,re.M))==1,file+' needs one title')
        links=LINK.findall(source)
        check(len(links)==source.count(']('),file+' unsupported link syntax')
        for label,href in links:
            if https(href):
                external.add(href.split('#')[0])
            else:
                path,_,mark=href.partition('#')
                check(path in public and (not mark or unquote(mark) in headings[path]),file+' → '+href)
                local+=1
        if file.startswith('references-'):
            for line in source.splitlines():
                if not line.startswith('- '):continue
                match=LINK.match(line[2:])
                check(match and https(match[2]),file+' reading entry')
                check(match[2] not in refs,file+' duplicate reference '+match[2])
                refs.add(match[2])
        if file.startswith('editions-'):
            for line in source.splitlines():
                if not line.startswith('- '):continue
                citation=LINK.match(line[2:])
                key=re.search(r' · `([a-zA-Z0-9_.-]+)` · \S',line)
                check(citation and key and key[1] in index,file+' edition ID')
                record=index[key[1]]
                check(not record.get('hold') and unquote(citation[2])==unquote(record['source']),
                      file+' wrong edition for '+key[1])
                check(key[1] not in listed,file+' repeated edition '+key[1])
                listed.add(key[1])
    check(required<=listed,'new editions absent from reading paths')
    print('Markdown files',len(public),'internal links',local,'external URLs',len(external),
          'further-reading entries',len(refs),'edition prompts',len(listed))


def audit_feed(feed,index,notes):
    wanted={m[1]:i for i in index if (m:=PG.fullmatch(i))}
    with tarfile.open(feed,'r|bz2') as archive:
        for member in archive:
            m=re.fullmatch(r'cache/epub/(\d+)/pg\1.rdf',member.name)
            if not m or m[1] not in wanted:continue
            i=wanted.pop(m[1])
            data=archive.extractfile(member).read()
            check(re.findall(rb'<dcterms:rights>(.*?)</dcterms:rights>',data)==[RIGHTS.encode()],i+' PG rights')
            expected=notes.get(i,{}).get('rdf_sha256')
            if expected:check(hashlib.sha256(data).hexdigest()==expected,i+' changed RDF, review required')
    check(not wanted, 'missing PG records')
    print('Gutenberg rights and recorded RDF digests verified')


def audit_passages(pages, copies, local):
    """Check the exact file and page/section the reader can actually open.

    A library may contain only a selection. Do not mistake the record of a
    different scan or a missing copy for a passage in the installed edition.
    """
    def key(url):
        return url.replace('%28','(').replace('%29',')')

    pdfs={key(b['url']):b['id'] for b in copies if b['format']=='pdf'}
    sections={b['id']:b.get('sections',{}) for b in copies if b['format']=='epub'}
    targets, anchors = set(), set()
    for file,document in pages.items():
        for _,href in LINK.findall(document):
            url,_,mark=href.partition('#')
            i=pdfs.get(key(url))
            if i and mark:
                check(re.fullmatch(r'page=[1-9]\d*',mark) and int(mark[5:])<=len(local[i]['parts']),
                      file+' invalid PDF page for '+i+' '+mark)
                targets.add((i,mark))
        for i,anchor in PG_ANCHOR.findall(document):
            if i in sections:
                check(anchor in sections[i],file+' missing or ambiguous passage for '+i+' '+anchor)
                anchors.add((i,anchor))
    return len(targets),len(anchors)


def audit_library(root,index,notes,required):
    local={b['id']:b for b in read(root/'catalog.json') if b['id'] in index and b['id'] not in HELD}
    check(required <= local.keys(),'review sample missing new editions')
    regenerated=0
    db=sqlite3.connect((root/'search.db').resolve().as_uri()+'?mode=ro',uri=True)
    try:
        check(db.execute('PRAGMA quick_check').fetchone()==('ok',),'search index')
        counts=dict(db.execute('SELECT book,count(*) FROM page GROUP BY book'))
        for i,b in local.items():
            entry=index[i]
            path=root/'books'/(i+'.'+entry['format'])
            check(digest(path)==b['sha256'],i+' local digest')
            if i in ILLUSTRATED:
                check([name for name,_ in epub(path)[1]]==b['parts'],i+' illustrated spine')
            check(len(b['parts'])==counts.get(i) and counts[i]>0,i+' index count')
            check(all(b.get(k)==entry.get(k) for k in ('title','author','translator','edition','language','rights','tags')),i+' metadata')
            if entry['sha256']!=b['sha256']:
                check(entry['format']=='epub' and entry['sha256']==b.get('source_sha256') and
                      not entry.get('title_page_credits'),i+' source revision')
                regenerated+=1
            elif i in notes and 'parts' in notes[i]:
                check(counts[i]==notes[i]['parts'] and path.stat().st_size==notes[i]['bytes'],i+' reviewed size')
        pages=guides()
        copies=available_books(local,root/'books',pages)
        check(len(copies)==len(local),'missing public edition in guides')
        pdfs,anchors=audit_passages(pages,copies,local)
        print('Distinct local PDF page targets',pdfs,'EPUB passage targets',anchors)
        print('Verified public books',len(local),'pages and sections',sum(counts[i] for i in local),
              'regenerated EPUBs',regenerated)
    finally:db.close()


def main():
    args=ArgumentParser(description=__doc__)
    args.add_argument('--baseline',help='Git commit for comparison and preservation checks')
    args.add_argument('--feed',type=Path,help='previously downloaded Gutenberg RDF archive')
    args.add_argument('--library',type=Path,help='verify known files in a private library, including all additions since baseline')
    options=args.parse_args()
    rows=read('catalog.json')
    groups=read('sources/works.json')
    notes=read('sources/editions.json')
    index=audit_catalog(rows,notes,groups)
    print('Catalog',stats(rows,groups))
    required=set()
    if options.baseline:
        def before(path):
            return subprocess.check_output(['git','show',options.baseline+':'+path])
        old=json.loads(before('catalog.json'))
        print('Baseline',stats(old,groups))
        required=index.keys()-{b['id'] for b in old}-HELD.keys()
        for b in old:
            i=b['id']
            check(i in index and b['sha256']==index[i]['sha256'],i+' lost edition')
            check(all(t in index[i]['tags'] for t in b['tags']),i+' lost shelf')
        for path in ['seeds/core-study.json','seeds/psychology.json']:
            check(before(path)==Path(path).read_bytes(),path+' changed')
        for i in required:
            if PG.fullmatch(i):check('rdf_sha256' in notes.get(i,{}),i+' missing provenance')
            else:check(index[i]['evidence'],i+' missing evidence')
        print('New eligible',len(required),'changed legacy metadata',sum(b!=index[b['id']] for b in old))
    audit_guides(index,required)
    if options.feed:audit_feed(options.feed,index,notes)
    if options.library:audit_library(options.library,index,notes,required)


if __name__=='__main__':
    main()
