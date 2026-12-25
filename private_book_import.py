"""Import verified private Thoth bundles, never as a distributed catalog."""
import hashlib
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import stat
import tempfile
import zipfile

MAX_FILE = 256 * 1024**2
MAX_TOTAL = 1024 * 1024**2
MAX_MEMBERS = 2048
MAX_MANIFEST = 2 * 1024**2


def _entry(name, directory):
    if not isinstance(name, str) or "\\" in name or "\x00" in name:
        raise ValueError("invalid member name")
    p = PurePosixPath(name)
    if p.is_absolute() or len(p.parts) != 2 or p.parts[0] != directory or any(
        x in (".", "..", "") for x in p.parts
    ) or p.as_posix() != name:
        raise ValueError(f"invalid {directory} member")
    if not p.name or len(p.name.encode()) > 200:
        raise ValueError("invalid member filename")
    return p


def _hash(path):
    h = hashlib.sha256()
    with Path(path).open("rb") as f:
        for chunk in iter(lambda: f.read(2**20), b""):
            h.update(chunk)
    return h.hexdigest()


def import_bundle(root, bundle):
    """Verify all bundle members, import private books, retain original sources."""
    from library_sync import import_private

    root = Path(root)
    root.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(bundle) as z:
        infos = z.infolist()
        if len(infos) > MAX_MEMBERS or sum(x.file_size for x in infos) > MAX_TOTAL:
            raise ValueError("private bundle size limit exceeded")
        names = set()
        for info in infos:
            if (
                info.filename in names
                or info.file_size > MAX_FILE
                or info.is_dir()
                or stat.S_ISLNK(info.external_attr >> 16)
                or info.flag_bits & 1
            ):
                raise ValueError("invalid private bundle member")
            names.add(info.filename)
        if "manifest.json" not in names or z.getinfo("manifest.json").file_size > MAX_MANIFEST:
            raise ValueError("missing or oversized manifest")
        manifest = json.loads(z.read("manifest.json"))
        if manifest.get("schema") != "thoth-private-import-v1":
            raise ValueError("unknown private bundle schema")
        books = manifest.get("books")
        sources = manifest.get("sources", [])
        if not isinstance(books, list) or not isinstance(sources, list) or not books:
            raise ValueError("invalid private bundle manifest")
        expected = {"manifest.json"}
        with tempfile.TemporaryDirectory(prefix=".thoth-private-", dir=root) as tmp:
            work = Path(tmp)
            for entries, folder, suffixes in [
                (books, "books", {".pdf", ".epub"}),
                (sources, "sources", {".md", ".txt", ".json"}),
            ]:
                for row in entries:
                    path = _entry(row["path"], folder)
                    name = path.as_posix()
                    if path.suffix.lower() not in suffixes or name in expected or name not in names:
                        raise ValueError("unsupported or duplicate private member")
                    expected.add(name)
                    if type(row["size"]) is not int or row["size"] != z.getinfo(name).file_size:
                        raise ValueError("private member size mismatch")
                    target = work / path
                    target.parent.mkdir(mode=0o700, exist_ok=True)
                    with z.open(name) as src, target.open("xb") as dst:
                        shutil.copyfileobj(src, dst, length=1024**2)
                    os.chmod(target, 0o600)
                    if _hash(target) != row["sha256"]:
                        raise ValueError("private member digest mismatch")
                    if folder == "books" and not isinstance(row.get("metadata"), dict):
                        raise ValueError("book metadata missing")
            if names != expected:
                raise ValueError("unlisted member in private bundle")
            outcomes = []
            for row in books:
                result = import_private(root, work / row["path"], metadata=row["metadata"])
                outcomes.append(result)
            original_dir = root / "import-sources"
            if original_dir.is_symlink():
                raise ValueError("private source directory must not be a symlink")
            original_dir.mkdir(mode=0o700, exist_ok=True)
            for row in sources:
                src = work / row["path"]
                dst = original_dir / f'{row["sha256"]}-{src.name}'
                if dst.exists():
                    if dst.is_symlink() or _hash(dst) != row["sha256"]:
                        raise ValueError("existing private source collision")
                    continue
                fd, tmpname = tempfile.mkstemp(prefix=".source-", dir=original_dir)
                try:
                    with os.fdopen(fd, "wb") as out, src.open("rb") as inp:
                        shutil.copyfileobj(inp, out, length=1024**2)
                    os.replace(tmpname, dst)
                finally:
                    if os.path.exists(tmpname):
                        os.unlink(tmpname)
            return outcomes
