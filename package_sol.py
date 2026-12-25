"""Create a small standalone directory for sol app install and a channel tarball."""
from pathlib import Path
import sys
import tarfile
from install_sol import stage

folder = Path(sys.argv[1])
folder.mkdir(parents=True, exist_ok=False)
stage(folder,portable=True)
with tarfile.open(folder.with_suffix('.tar.gz'),'x:gz') as out:
    out.add(folder,arcname='thoth')
