"""Small, replaceable offline peer pages. No network or file acquisition."""
from contextlib import closing
from datetime import datetime, timezone
import json
import re
import sqlite3

import bibliography as bib
from peer_catalog import descriptor

SCHEMA='bibliotheca-selected/1'
MAX_BYTES=96*1024
FILE='selected-catalogs.sqlite3'
FIELDS={'title','author','edition','language','date','format','category','subject','doi','isbn'}


def normalize(raw):
    if not isinstance(raw,dict) or set(raw)-FIELDS:
        raise ValueError('Only bibliographic fields are accepted')
    row={k:bib.text(v) for k,v in raw.items()}
    if any(not row.get(k) for k in FIELDS-{'doi','isbn'}):
        raise ValueError('Missing bibliographic fields')
    if (not re.fullmatch(r'[a-z]{2,3}(-[a-z0-9]{2,8})?',row['language']) or
            not re.fullmatch(r'[a-z][a-z0-9-]{0,19}',row['format']) or
            not re.fullmatch(r'[0-9]{4}|undated',row['date'])):
        raise ValueError('Invalid language, format or year')
    for k in ('subject','category'):
        if len(row[k])>48:
            raise ValueError('Subject too long')
        row[k]=row[k].capitalize()
    if 'isbn' in row:
        row['isbn']=bib.isbn13(row['isbn'])
    if 'doi' in row and not re.fullmatch(r'10\.[0-9]{4,9}/[-._;()/:a-z0-9]+',row['doi']):
        raise ValueError('Invalid DOI')
    return row


def unpack(raw,peers,name):
    if len(raw)>MAX_BYTES:
        raise ValueError('Snapshot exceeds 96 KiB')
    data=bib.parse(raw)
    if (not isinstance(data,dict) or set(data)!={'schema','peer','records'} or
            data['schema']!=SCHEMA or not isinstance(data['records'],list) or
            not 1<=len(data['records'])<=32):
        raise ValueError('Expected a selected catalog page of 1–32 records')
    peer=descriptor(data['peer'],True)
    if peer not in peers or peer['name']!=name:
        raise ValueError('Choose the pinned name and origin for this page')
    return peer,[normalize(r) for r in data['records']]


def update(profile,peer,rows):
    """None means explicit removal. Never clear an existing selection on an empty response."""
    if rows==[]:
        raise ValueError('Empty replacement')
    profile.mkdir(mode=0o700,parents=True,exist_ok=True)
    origin,name=peer['origin'],peer['name']
    stamp=datetime.now(timezone.utc).isoformat(timespec='seconds')
    with closing(sqlite3.connect(profile/FILE)) as db, db:
        db.executescript("""
          CREATE TABLE IF NOT EXISTS pages(origin TEXT PRIMARY KEY,name TEXT UNIQUE,stamp TEXT);
          CREATE TABLE IF NOT EXISTS items(origin TEXT,key TEXT,data TEXT,PRIMARY KEY(origin,key));
          CREATE VIRTUAL TABLE IF NOT EXISTS lookup USING fts5(origin UNINDEXED,key UNINDEXED,words,
              tokenize="unicode61 remove_diacritics 2 categories 'L* N* M*'");
        """)
        db.execute('BEGIN IMMEDIATE')
        existing=db.execute('SELECT name FROM pages WHERE origin=?',(origin,)).fetchone()
        if existing and existing[0]!=name:
            raise ValueError('Origin already indexed under another name')
        for table in ('pages','items','lookup'):
            db.execute('DELETE FROM '+table+' WHERE origin=?',(origin,))
        if rows is None:
            return
        if db.execute('SELECT count(*) FROM pages').fetchone()[0]>=4:
            raise ValueError('Four catalog limit reached')
        db.execute('INSERT INTO pages VALUES(?,?,?)',(origin,name,stamp))
        for row in rows:
            key=bib.identity(row)
            db.execute('INSERT INTO items VALUES(?,?,?)',(origin,key,bib.encode(row)))
            db.execute('INSERT INTO lookup VALUES(?,?,?)',(origin,key,' '.join([name,*row.values()])))
        # Reject ambiguous shared identifiers before committing the replacement.
        seen={}
        for key,raw in db.execute('SELECT key,data FROM items'):
            item=json.loads(raw)
            for field in ('isbn','doi'):
                if field in item:
                    value=item[field]
                    if (seen.setdefault((field,key),value)!=value or
                            seen.setdefault((field,value),key)!=key):
                        raise ValueError('Conflicting edition identifiers')


def catalogs(profile):
    if not (profile/FILE).is_file():
        return []
    with closing(sqlite3.connect(profile/FILE)) as db:
        return [dict(name=name,origin=origin,stamp=stamp,count=n) for name,origin,stamp,n in
                db.execute('SELECT name,origin,stamp,count(*) FROM pages JOIN items USING(origin) GROUP BY origin ORDER BY name')]


def search(profile,query):
    if not (profile/FILE).is_file():
        return []
    with closing(sqlite3.connect(profile/FILE)) as db:
        if query:
            match=bib.match_terms(query)
            return ['selected-'+k for k, in db.execute(
                'SELECT DISTINCT key FROM lookup WHERE lookup MATCH ?',(match,))] if match else []
        merged={}
        for key,data,origin,name,stamp in db.execute(
                'SELECT key,data,origin,name,stamp FROM items JOIN pages USING(origin) ORDER BY name,key'):
            row=json.loads(data)
            tag=[row.pop('category'),row.pop('subject')]
            b=merged.setdefault(key,dict(row,id='selected-'+key,operator='Local selection',
                source=origin,provider=name,sources=[],provenance=[],tags=[],parts=[],aliases=[],
                metadataOnly=True,availability='Offline metadata only',
                rights='No files, access links or artwork stored.'))
            for field in ('isbn','doi'):
                if field in row:
                    b[field]=row[field]
            if tag not in b['tags']:
                b['tags'].append(tag)
            b['sources'].append(name)
            b['provenance'].append(f'{name} · {origin} · {stamp}')
        return list(merged.values())
