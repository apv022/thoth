"""Opt-in, operator-only catalog exchange. No automatic or browser networking."""
import json
import os
import re
import time
from urllib.parse import urlsplit

from nostr_sdk import Event, EventBuilder, Keys, Kind, Tag
from websockets.sync.client import connect
from websockets.exceptions import WebSocketException

from bibliography import SCHEMA, encode, parse, identity, normalize, save, backup, MAX_BYTES

KIND=30078
TOPIC='bibliotheca-solis-v1'


def tags(row):
    return [['d',TOPIC+':'+identity(row)],['t',TOPIC]]


def sign(row,keys):
    row=normalize(row)
    content=encode({'schema':SCHEMA,'record':row})
    builder=EventBuilder(Kind(KIND),content).tags([Tag.parse(t) for t in tags(row)])
    return json.loads(builder.sign_with_keys(keys).as_json())


def verify(event):
    if (not isinstance(event,dict) or len(encode(event).encode())>7500
            or set(event)!={'id','pubkey','sig','kind','created_at','tags','content'}
            or event['kind']!=KIND or type(event['created_at']) is not int
            or not 0<event['created_at']<=time.time()+300 or not isinstance(event['content'],str)):
        raise ValueError('Invalid event envelope')
    try:
        parsed=Event.from_json(encode(event))
        valid=parsed.verify() and json.loads(parsed.as_json())==event
    except Exception as exc:
        raise ValueError('Malformed signed event') from exc
    if not valid:
        raise ValueError('Invalid signature or event ID')
    payload=parse(event['content'])
    if not isinstance(payload,dict) or set(payload)!={'schema','record'} or payload['schema']!=SCHEMA:
        raise ValueError('Unsupported event')
    row=normalize(payload['record'])
    if event['tags']!=tags(row) or payload['record']!=row:
        raise ValueError('Invalid edition binding')
    return row


def relay_url(value):
    url=urlsplit(value)
    if (not url.hostname or url.username is not None or url.query or url.fragment or
            not (url.scheme=='wss' or (url.scheme=='ws' and url.hostname in ('127.0.0.1','::1')))):
        raise ValueError('Use wss or loopback ws relays without credentials')
    return value


def session(db,url,request,trust):
    with connect(url,open_timeout=5,close_timeout=1,max_size=16384,max_queue=4,
                 compression=None,proxy=None) as ws:
        ws.send(encode(request))
        deadline=time.monotonic()+8
        added=rejected=0
        for _ in range(64):
            remaining=deadline-time.monotonic()
            if remaining<=0:
                raise TimeoutError()
            msg=parse(ws.recv(timeout=remaining))
            if not isinstance(msg,list) or len(msg)<2:
                continue
            if request[0]=='EVENT':
                if msg[:2]==['OK',request[1]['id']]:
                    if len(msg)<3 or msg[2] is not True:
                        raise ValueError('Publication refused')
                    return 'accepted '+request[1]['id']
                continue
            if msg[:2]==['EOSE','solis']:
                # This dedicated socket closes on return, ending the subscription.
                break
            if msg[:2]==['CLOSED','solis']:
                raise ValueError('Subscription refused')
            if msg[:2]!=['EVENT','solis'] or len(msg)!=3:
                continue
            try:
                event=msg[2]
                if not isinstance(event,dict) or event.get('pubkey') not in trust:
                    raise ValueError('Untrusted author')
                row=verify(event)
                with db:
                    inserted=save(db,row,event)
                    if len(backup(db))>MAX_BYTES:
                        raise ValueError('Catalog full')
                added+=inserted
            except (ValueError,TypeError,RecursionError):
                rejected+=1
        return f'{added} added, {rejected} rejected'


def exchange(db,args):
    urls=list(dict.fromkeys(map(relay_url,args.relay)))
    if not 1<=len(urls)<=4:
        raise ValueError('Supply one to four relays')
    trust=set()
    if args.command=='publish':
        if not args.confirm_cc0:
            raise ValueError('Explicit confirmation required')
        found=db.execute('SELECT record FROM editions WHERE id=?',(args.id.removeprefix('bib-'),)).fetchone()
        if not found:
            raise ValueError('Choose one imported open metadata ID')
        try:
            keys=Keys.parse(os.environ['SOLIS_SECRET'])
        except Exception:
            raise ValueError('Set SOLIS_SECRET for this invocation only') from None
        request=['EVENT',sign(json.loads(found[0]),keys)]
    else:
        trust=set(args.trust)
        if not 1<=len(trust)<=16 or not all(re.fullmatch('[0-9a-f]{64}',k) for k in trust):
            raise ValueError('Pin trusted hex public keys')
        filt={'kinds':[KIND],'#t':[TOPIC],'authors':sorted(trust),'limit':32}
        if args.send_search:
            filt['search']=args.send_search[:128]
        request=['REQ','solis',filt]
    # Persist a per-profile cooldown across invocations, without storing URLs or queries.
    with db:
        db.execute('CREATE TABLE IF NOT EXISTS rate(action TEXT PRIMARY KEY, last INTEGER)')
        db.execute('BEGIN IMMEDIATE')
        now=int(time.time())
        last=db.execute('SELECT last FROM rate WHERE action=?',(args.command,)).fetchone()
        if last and now-last[0]<10:
            raise ValueError('Wait ten seconds between relay operations')
        db.execute('INSERT OR REPLACE INTO rate VALUES(?,?)',(args.command,now))
    successes=0
    for url in urls:
        try:
            print(url,session(db,url,request,trust))
            successes+=1
        except (WebSocketException,OSError,ValueError,RecursionError) as exc:
            print(url,'unavailable or refused',type(exc).__name__)
    if not successes:
        raise ValueError('No relay completed the request')
