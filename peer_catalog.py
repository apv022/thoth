"""Operator-pinned browser search peers. No server-side network requests."""
import argparse
import json
from pathlib import Path
import re
import time

import bibliography as bib

TOPIC='bibliotheca-peer-v1'
ORIGIN=re.compile(r'https://(?:[a-z][a-z0-9-]{0,62}\.)+[a-z]{2,63}')


def descriptor(data,loopback=False):
    if not isinstance(data,dict) or set(data)!={'name','origin'}:
        raise ValueError('Expected peer name and origin')
    name=bib.text(data['name'])
    origin=bib.text(data['origin'])
    local=loopback and re.fullmatch(r'http://127\.0\.0\.1:[0-9]{4,5}',origin)
    if not 1<=len(name)<=40 or not (ORIGIN.fullmatch(origin) or local):
        raise ValueError('Use a plain HTTPS DNS origin or an explicit loopback test port')
    if local and not 1024<=int(origin.split(':')[-1])<=65535:
        raise ValueError('Invalid test port')
    return dict(name=name,origin=origin)


def configured(path):
    if not path:
        return []
    with Path(path).open('rb') as f:
        raw=f.read(8193)
    if len(raw)>8192:
        raise ValueError('Peer list too large')
    items=bib.parse(raw)
    if not isinstance(items,list) or not 1<=len(items)<=4:
        raise ValueError('Choose one to four peers')
    peers=[descriptor(item,True) for item in items]
    for key in ('name','origin'):
        if len({p[key].casefold() for p in peers})!=len(peers):
            raise ValueError('Duplicate peer')
    return peers


def inspect_event(raw,trust):
    from nostr_sdk import Event
    if len(raw)>8192:
        raise ValueError('Advertisement too large')
    obj=bib.parse(raw)
    event=Event.from_json(bib.encode(obj))
    if (not event.verify() or json.loads(event.as_json())!=obj or obj['pubkey']!=trust or
            obj['kind']!=30078 or obj['tags']!=[['d',TOPIC],['t',TOPIC]] or
            not time.time()-7*86400<obj['created_at']<time.time()+300):
        raise ValueError('Invalid, stale or untrusted peer advertisement')
    return descriptor(bib.parse(obj['content']))


if __name__=='__main__':
    cli=argparse.ArgumentParser(description='Inspect one signed peer candidate offline. Does not enable it.')
    cli.add_argument('event',type=Path)
    cli.add_argument('--trust',required=True)
    args=cli.parse_args()
    with args.event.open('rb') as f:
        print(bib.encode(inspect_event(f.read(8193),args.trust)))
