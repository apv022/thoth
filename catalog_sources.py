"""Offline bibliographic adapters. No HTTP client, file acquisition or publication."""
from contextlib import closing
import re
from urllib.parse import quote, urlsplit

import bibliography as bib

REGISTRY = {
    'node': 'Authorized metadata snapshot v1',
    'openlibrary': 'Search API work metadata',
    'ia': 'Advanced Search open text metadata only, no CDL',
    'hathitrust': 'HathiFiles public-domain holdings metadata',
    'crossref': 'REST works bibliographic facts',
    'google-books': 'Volumes v1 disabled pending permission, no indexing',
    'oclc': 'WorldCat authorization required, disabled',
    **{k: 'Historical provenance only, unsupported' for k in (
        'libgen-rs','libgen-li','sci-mag','sci-hub','z-library','z-library-chinese',
        'duxiu-chaoxing','direct-uploads','magzdb','nexus-stc','other-metadata')}
}
UNKNOWN='Unknown'
OPEN='Reported open by provider · verify at source'
ACCESS={'unknown':UNKNOWN,'open':OPEN,'authorized':'Operator reports authorized external access'}
NODE='bibliotheca-solis/node/1'


def one(value):
    return next(iter(value),None) if isinstance(value,list) else value


def identifier(value):
    if not isinstance(value,str) or not re.fullmatch(r'[A-Za-z0-9][A-Za-z0-9_.-]{0,125}',value):
        raise ValueError('Invalid provider identifier')
    return value


def facts(title,author,source,edition,year=None,language=None,**extra):
    date=str(year or '')[:4]
    lang=one(language)
    return dict(title=title,author=one(author) or 'Unknown author',source=source,
                language=lang if isinstance(lang,str) and re.fullmatch('[a-z]{2,3}',lang) else 'und',
                date=date if re.fullmatch('[0-9]{4}',date) else 'undated',format='work',
                edition=edition,**extra)


def provider_rows(provider,raw):
    if provider=='hathitrust':
        # Headerless HathiFiles TSV. Restrict to worldwide PD and full view.
        for line in raw.decode('utf8').splitlines():
            cols=line.split('\t')
            if len(cols)<26 or cols[1:3]!=['allow','pd'] or not cols[3].isdigit():
                raise ValueError('Expected full-view PD HathiFiles rows')
            yield facts(cols[11],cols[25],'https://catalog.hathitrust.org/Record/'+cols[3],
                        'HathiTrust '+identifier(cols[3]),language=cols[18]),OPEN
        return
    data=bib.parse(raw)
    if provider=='node':
        if set(data)!={'schema','records'} or data['schema']!=NODE:
            raise ValueError('Expected node snapshot v1')
        items=data['records']
    elif provider=='openlibrary':
        items=data['docs']
    elif provider=='ia':
        items=data['response']['docs']
    elif provider=='crossref':
        items=data['message']['items']
    else:
        raise ValueError('Provider is disabled for indexing')
    if not isinstance(items,list) or len(items)>bib.MAX_RECORDS:
        raise ValueError('Invalid record list')
    for item in items:
        if not isinstance(item,dict):
            raise ValueError('Expected record')
        if provider=='node':
            yield item,ACCESS[item.pop('availability','unknown')]
        elif provider=='openlibrary':
            key=item['key'].removeprefix('/works/')
            if not re.fullmatch('OL[0-9]+W',key):
                raise ValueError('Expected Open Library work')
            yield facts(item['title'],item.get('author_name'),'https://openlibrary.org/works/'+key,
                        'Open Library '+key,item.get('first_publish_year')),UNKNOWN
        elif provider=='ia':
            license_url=one(item['licenseurl'])
            if (item['mediatype']!='texts' or item.get('access-restricted-item') not in (False,'false')
                    or not re.fullmatch(r'https?://creativecommons\.org/(?:publicdomain/(?:zero|mark)/1\.0|licenses/by(?:-sa)?/4\.0)/?',license_url)):
                raise ValueError('Expected unrestricted text and explicit open rights')
            key=identifier(item['identifier'])
            yield facts(item['title'],item.get('creator'),'https://archive.org/details/'+key,
                        'Internet Archive '+key,item.get('year'),item.get('language')),OPEN
        else:
            doi=item['DOI']
            author=one(item.get('author')) or {}
            name=author.get('name') or ' '.join([author.get('given',''),author.get('family','')]).strip()
            year=item.get('issued',{}).get('date-parts',[[None]])[0][0]
            yield facts(one(item['title']),name,'https://doi.org/'+quote(doi,safe='/'),
                        'Crossref '+doi,year,item.get('language'),doi=doi),UNKNOWN


def external(action, approved, status):
    """Only an operator may pin a provider host. A snapshot cannot opt itself in."""
    kind=action['kind']
    url=bib.text(action['url'])
    host=urlsplit(url).hostname
    if (not host or host not in approved or
            not re.fullmatch(r'(?:[a-z0-9][a-z0-9-]{0,62}\.)+[a-z]{2,63}',host)
            or not url.startswith('https://'+host+'/')
            or not re.fullmatch(r'/[A-Za-z0-9._~/-]+',urlsplit(url).path)
            or url!='https://'+host+urlsplit(url).path
            or any(x in ('.','..','') for x in urlsplit(url).path[1:].split('/'))):
        raise ValueError('Expected an approved provider HTTPS URL with a plain path')
    result=dict(kind=kind,url=url,host=host)
    fields={'kind','url'}
    if kind=='download':
        fields.update(('media','rights'))
        media=action['media']
        rights=bib.text(action['rights'])
        if (status not in (OPEN,ACCESS['authorized']) or not rights or
                media not in ('epub','pdf','txt') or not url.lower().endswith('.'+media)):
            raise ValueError('Expected explicitly authorized matching book format and rights')
        result.update(media=media,rights=rights)
    elif kind not in ('lend','reference'):
        raise ValueError('Unsupported access action')
    if set(action)!=fields:
        raise ValueError('Unexpected access fields')
    return result


def ingest(profile,provider,operator,raw,approved=()):
    if len(raw)>bib.MAX_BYTES:
        raise ValueError('Snapshot exceeds 4 MiB')
    operator=identifier(operator)
    count=0
    try:
        with closing(bib.connect(profile,nodes=True)) as db, db:
            for n,(item,status) in enumerate(provider_rows(provider,raw),1):
                if n>bib.MAX_RECORDS:
                    raise ValueError('Too many records')
                action=item.pop('access',None)
                row=bib.edition(item)
                if action is not None:
                    row['access']=external(action,approved,status)
                elif provider!='node':
                    # Provider adapters construct citations from identifiers, never supplied links.
                    row['access']=dict(kind='reference',url=row['source'],host=urlsplit(row['source']).hostname)
                row.update(operator=operator,provider=provider,availability=status,
                           metadata_license='Operator authorized · no redistribution assumed')
                count+=bib.save(db,row)
    except (AttributeError,IndexError,TypeError,KeyError) as exc:
        raise ValueError('Malformed provider metadata') from exc
    return count
