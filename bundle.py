"""Package a verified local collection. Run after build.py and verify.py."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import zipfile

def bundle(dest, pdfs=False):
    root=Path('library/local')
    files=[Path(s) for s in subprocess.check_output(['git','ls-files','-z']).decode().split('\0') if s]
    files.extend(root/s for s in ('catalog.json','pd','search.db'))
    files.extend(root/'books'/(b['id']+'.'+b['format']) for b in json.loads(Path('catalog.json').read_text()))
    with zipfile.ZipFile(dest,'x',allowZip64=True) as archive:
        for path in files:
            if (path.suffix=='.pdf')!=pdfs: continue
            mode=zipfile.ZIP_STORED if path.suffix in ('.epub','.pdf') else zipfile.ZIP_DEFLATED
            archive.write(path,'Thoth/'+str(path),compress_type=mode,compresslevel=1)
    if dest.stat().st_size>=2**31: raise ValueError('Exceeds the GitHub release asset size limit')
    with zipfile.ZipFile(dest) as archive:
        if archive.testzip() is not None: raise ValueError('Damaged ZIP')
    with dest.open('rb') as f:
        digest=hashlib.file_digest(f,'sha256').hexdigest()
    dest.with_suffix('.zip.sha256').write_text(f'{digest}  {dest.name}\n')
    print(dest,dest.stat().st_size,digest)

if __name__=='__main__':
    folder=Path(sys.argv[1])
    folder.mkdir(parents=True,exist_ok=True)
    bundle(folder/'Thoth-reader.zip')
    bundle(folder/'Thoth-pages.zip',pdfs=True)
