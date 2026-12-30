"""Bibliotheca Solis v1. This database never contains a reader's private catalog."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
import unicodedata
from urllib.parse import urlsplit

SCHEMA = 'bibliotheca-solis/1'
MAX_RECORDS = 500
MAX_BYTES = 4 * 1024**2
FIELDS = {'title','author','language','date','format','edition','source','metadata_license',
          'isbn','doi','aliases'}


def encode(obj):
    return json.dumps(obj, ensure_ascii=False, sort_keys=True, separators=(',',':'))


def unique(pairs):
    obj = dict(pairs)
    if len(obj) != len(pairs):
        raise ValueError('Duplicate field')
    return obj


def parse(raw):
    if len(raw) > MAX_BYTES:
        raise ValueError('Catalog exceeds 4 MiB')
    return json.loads(raw, object_pairs_hook=unique)


def text(value):
    if not isinstance(value,str) or len(value)>300 or any(
            unicodedata.category(c) in ('Cc','Cs','Cf') for c in value):
        raise ValueError('Invalid text')
    return unicodedata.normalize('NFC',' '.join(value.split()))


def isbn13(value):
    s = re.sub(r'[\s-]', '', value).upper()
    if re.fullmatch('[0-9]{9}[0-9X]',s):
        if sum((10-i)*int(n if n!='X' else 10) for i,n in enumerate(s))%11:
            raise ValueError('Invalid ISBN-10')
        s='978'+s[:9]
        s+=str(-sum(int(n)*(1 if i%2==0 else 3) for i,n in enumerate(s))%10)
    if not re.fullmatch('97[89][0-9]{10}',s) or sum(
            int(n)*(1 if i%2==0 else 3) for i,n in enumerate(s))%10:
        raise ValueError('Invalid ISBN')
    return s


def normalize(raw):
    if not isinstance(raw,dict) or set(raw)-FIELDS or raw.get('metadata_license')!='CC0-1.0':
        raise ValueError('Only the CC0 metadata schema is accepted')
    return edition(raw)


def edition(raw):
    # Shared field checks. Nostr and the portable public catalog always use normalize.
    if not isinstance(raw,dict) or set(raw)-FIELDS:
        raise ValueError('Unexpected edition fields')
    row={k:text(v) for k,v in raw.items() if k!='aliases'}
    aliases=raw.get('aliases',[])
    if not isinstance(aliases,list) or len(aliases)>10:
        raise ValueError('Invalid aliases')
    row['aliases']=sorted(set(map(text,aliases)))
    if not all(row.get(k) for k in ('title','author','date','source','edition')):
        raise ValueError('Missing edition information')
    url=urlsplit(row['source'])
    if (url.scheme!='https' or not url.hostname or url.username is not None or url.query
            or url.fragment or '\\' in row['source'] or ' ' in row['source']):
        raise ValueError('Expected a public HTTPS citation')
    if not re.fullmatch('[a-z]{2,3}(-[A-Za-z0-9]{2,8})*',row.get('language','')):
        raise ValueError('Invalid language')
    if row.get('format') not in ('print','epub','pdf','text','work'):
        raise ValueError('Invalid format')
    if row['date']!='undated' and not re.fullmatch(r'[0-9]{4}(-[0-9]{2}(-[0-9]{2})?)?',row['date']):
        raise ValueError('Invalid date')
    if 'isbn' in row:
        row['isbn']=isbn13(row['isbn'])
    if 'doi' in row:
        doi=re.sub(r'^(https://doi.org/|doi:\s*)','',row['doi'].casefold())
        if not re.fullmatch(r'10\.[0-9]{4,9}/[-._;()/:a-z0-9]+',doi):
            raise ValueError('Invalid DOI')
        row['doi']=doi
    if len(encode(row).encode())>4096:
        raise ValueError('Edition exceeds 4 KiB')
    return row


def identity(row):
    # Never conflate translations, different publication years or formats by title.
    key=[row[k].casefold() for k in ('title','author','language','edition','date','format')]
    return hashlib.sha256(encode(key).encode()).hexdigest()


def connect(profile, *, nodes=False):
    profile.mkdir(mode=0o700,parents=True,exist_ok=True)
    db=sqlite3.connect(profile/('node-index.sqlite3' if nodes else 'bibliotheca.sqlite3'))
    db.executescript('''
      CREATE TABLE IF NOT EXISTS editions(id TEXT PRIMARY KEY, isbn TEXT UNIQUE, doi TEXT UNIQUE,
          fingerprint TEXT UNIQUE, record TEXT, event TEXT);
      CREATE VIRTUAL TABLE IF NOT EXISTS lookup USING fts5(id UNINDEXED, words,
          tokenize="unicode61 remove_diacritics 2 categories 'L* N* M*'");
    ''')
    return db


def index_text(row):
    return ' '.join(str(row.get(k,'') or '') for k in
                    ('title','author','language','edition','date','format','isbn','doi','source'))+' '+' '.join(row['aliases'])


def save(db,row,event=None):
    key=identity(row)
    found=db.execute('SELECT id,record,event FROM editions WHERE isbn=? OR doi=? OR fingerprint=?',
                     (row.get('isbn'),row.get('doi'),key)).fetchall()
    if found:
        if len(found)!=1:
            raise ValueError('Identifiers refer to different records')
        edition,previous,proof=found[0]
        old=json.loads(previous)
        if any(old.get(k) and row.get(k) and old[k].casefold()!=row[k].casefold()
               for k in ('isbn','doi','language','format','date','title','author','edition')):
            raise ValueError('Conflicting edition claims')
        # An event attests to its exact content. Never merge unsigned fields into it.
        if old==row and event and not proof:
            db.execute('UPDATE editions SET event=? WHERE id=?',(encode(event),edition))
        return 0
    if db.execute('SELECT count(*) FROM editions').fetchone()[0]>=MAX_RECORDS:
        raise ValueError('Catalog full')
    db.execute('INSERT INTO editions VALUES(?,?,?,?,?,?)',
               (key,row.get('isbn'),row.get('doi'),key,encode(row),encode(event) if event else None))
    db.execute('INSERT INTO lookup VALUES(?,?)',(key,index_text(row)))
    return 1


def load(db,raw):
    data=parse(raw)
    if (not isinstance(data,dict) or set(data)!={'schema','records'} or data['schema']!=SCHEMA
            or not isinstance(data['records'],list) or len(data['records'])>MAX_RECORDS):
        raise ValueError('Expected v1 catalog with up to 500 records')
    count=0
    with db:
        for item in data['records']:
            if isinstance(item,dict) and set(item)=={'event'}:
                from solis_nostr import verify
                count+=save(db,verify(item['event']),item['event'])
            else:
                count+=save(db,normalize(item))
        if len(backup(db))>MAX_BYTES:
            raise ValueError('Catalog full')
    return count


def backup(db):
    rows=[{'event':json.loads(event)} if event else json.loads(raw)
          for raw,event in db.execute('SELECT record,event FROM editions ORDER BY id')]
    return encode(dict(schema=SCHEMA,records=rows)).encode()


def match_terms(query):
    terms=''.join(c if unicodedata.category(c)[0] in 'LNM' else ' ' for c in unicodedata.normalize('NFC',query)).split()
    if not terms:
        return None
    match=' AND '.join('"'+t+'"*' for t in terms[:12])
    if re.fullmatch('[0-9Xx -]{10,20}',query):
        try:
            match='"'+isbn13(query)+'"'
        except ValueError:
            pass
    return match


def search(profile,query='', *, include_nodes=False,include_selected=False):
    rows=_search(profile,query,False)
    if include_nodes:
        rows.extend(_search(profile,query,True))
    if include_selected:
        import selected_catalogs
        rows.extend(selected_catalogs.search(profile,query))
    return rows


def _search(profile,query,nodes):
    prefix='node-' if nodes else 'bib-'
    if not (profile/('node-index.sqlite3' if nodes else 'bibliotheca.sqlite3')).is_file():
        return []
    with closing(connect(profile,nodes=nodes)) as db:
        if query:
            match=match_terms(query)
            if not match:
                return []
            return [prefix+i for (i,) in db.execute(
                'SELECT id FROM lookup WHERE lookup MATCH ? ORDER BY rank',(match,))]
        rows=[]
        for key,raw,proof in db.execute('SELECT id,record,event FROM editions ORDER BY id'):
            row=json.loads(raw)
            row.update(id=prefix+key,metadataOnly=True,tags=[['Open catalog','CC0 metadata']],
                       parts=[],rights='Metadata only. No file or artwork rights granted.')
            if nodes:
                row['tags']=[['Node catalogs',row['operator']]]
            if proof:
                event=json.loads(proof)
                row.update(signer=event['pubkey'],eventId=event['id'])
            rows.append(row)
        return rows


def main():
    os.umask(0o077)
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--profile',type=Path,help='Separate catalog directory. Defaults to Sol appdata.')
    commands=parser.add_subparsers(dest='command',required=True)
    for name in ('import','export'):
        commands.add_parser(name).add_argument('file',type=Path)
    commands.add_parser('search').add_argument('query',nargs='?',default='')
    for name in ('publish','discover'):
        p=commands.add_parser(name)
        p.add_argument('--relay',action='append',required=True)
        if name=='publish':
            p.add_argument('id')
            p.add_argument('--confirm-cc0',action='store_true',required=True)
        else:
            p.add_argument('--trust',action='append',required=True)
            p.add_argument('--send-search',help='Opt in to sending this search to NIP-50 relays')
    commands.add_parser('sources')
    p=commands.add_parser('index')
    p.add_argument('provider')
    p.add_argument('file',type=Path)
    p.add_argument('--operator',required=True)
    p.add_argument('--allow-provider',action='append',default=[],metavar='HOST',
                   help='Approve an exact HTTPS hostname for authorized snapshot actions')
    p.add_argument('--authorized',required=True,action='store_true')
    commands.add_parser('selections')
    for cmd in ('select','unselect'):
        p=commands.add_parser(cmd)
        p.add_argument('--peer',required=True)
        if cmd=='select':
            p.add_argument('--peers',type=Path,required=True)
            p.add_argument('--authorized',action='store_true',required=True)
            p.add_argument('file',type=Path)
    p=commands.add_parser('serve')
    p.add_argument('--public-catalogs',action='store_true',help='Enable direct browser search of official sources')
    p.add_argument('--local-cache',action='store_true',help='Offer private browser caching with public search')
    p.add_argument('--sample',action='store_true',help='Include an original CC0 reader test story')
    p.add_argument('--share-selected',action='store_true')
    p.add_argument('--peers',type=Path,help='Explicit trusted browser search origins')
    p.add_argument('--share-node-metadata',action='store_true')
    p.add_argument('--port',type=int,default=8788)
    args=parser.parse_args()
    if args.command=='sources':
        from catalog_sources import REGISTRY
        for source,status in REGISTRY.items():
            print(source,status,sep='\t')
        return
    if args.command=='serve':
        if not args.profile:
            parser.error('Choose an explicit public metadata profile')
        from solis_web import serve
        return serve(args.profile,args.port,args.share_node_metadata,args.peers,args.share_selected,
                     public=args.public_catalogs,sample=args.sample,local_cache=args.local_cache)
    profile=args.profile
    if not profile:
        try:
            from install_sol import default_sol
        except ModuleNotFoundError:
            parser.error('Specify --profile PATH for offline catalog commands in the web package')
        profile=default_sol()/'appdata/thoth'
    if args.command in ('select','unselect','selections'):
        import selected_catalogs as selected
        from peer_catalog import configured
        if args.command=='select':
            with args.file.open('rb') as f:
                peer,rows=selected.unpack(f.read(selected.MAX_BYTES+1),configured(args.peers),args.peer)
            selected.update(profile,peer,rows)
        if args.command=='unselect':
            peer=next((p for p in selected.catalogs(profile) if p['name']==args.peer),None)
            if not peer:
                parser.error('Unknown selection')
            selected.update(profile,peer,None)
        print(encode(selected.catalogs(profile)))
        return
    if args.command=='index':
        from catalog_sources import ingest
        with args.file.open('rb') as f:
            print(ingest(profile,args.provider,args.operator,f.read(MAX_BYTES+1),args.allow_provider),'new node records')
        return
    if args.command=='search':
        ids=set(search(profile,args.query,include_nodes=True,include_selected=True)) if args.query else None
        for row in search(profile,include_nodes=True,include_selected=True):
            if ids is None or row['id'] in ids:
                print(row['id'],row['title'],row['author'],row['source'])
        return
    with closing(connect(profile)) as db:
        if args.command=='import':
            with args.file.open('rb') as f:
                print(load(db,f.read(MAX_BYTES+1)),'new records')
        elif args.command=='export':
            with args.file.open('xb') as f:
                f.write(backup(db))
        else:
            from solis_nostr import exchange
            exchange(db,args)


if __name__=='__main__':
    try:
        main()
    except (ValueError,OSError,sqlite3.Error,RecursionError,ImportError) as exc:
        raise SystemExit(str(exc))
