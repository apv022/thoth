"""Stream the PG RDF feed to a local eligibility list."""
import sys,tarfile,re
from pathlib import Path
Path("library/local").mkdir(parents=True,exist_ok=True)
with tarfile.open(sys.argv[1],'r|bz2') as archive, open('library/local/pd','w',buffering=1) as out:
 for item in archive:
    match=re.fullmatch(r'cache/epub/(\d+)/pg\1.rdf',item.name)
    if match and re.findall(rb'<dcterms:rights>(.*?)</dcterms:rights>',archive.extractfile(item).read())==[b'Public domain in the USA.']:
        print(match[1], file=out)
