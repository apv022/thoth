"""Local Wireframes editor, bounded discovery worker and read-only export."""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import sqlite3
from contextlib import closing
import tempfile
import time
from urllib.parse import urlsplit
from urllib.request import build_opener, HTTPRedirectHandler

from library_sync import reviewed_catalog

HERE = Path(__file__).resolve().parent
NAME = "wireframes.json"
LIMIT = 8 * 1024**2
ASSETS = ("study.html", "study.css", "study.js", "board.js")


def write_assets(directory):
    for name in ASSETS:
        write(directory / name, (HERE / name).read_bytes())
    icon = HERE / "sol/icon.svg"
    if not icon.is_file():
        icon = HERE / "icon.svg"  # Staged Sol app
    write(directory / "icon.svg", icon.read_bytes())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def encode(data):
    return (
        json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n"
    ).encode()


def unique(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), "duplicate JSON key")
    return obj


def read(path):
    require(
        not path.is_symlink() and path.is_file() and path.stat().st_size <= LIMIT,
        f"Expected regular file up to 8 MiB: {path.name}",
    )
    return json.loads(path.read_bytes(), object_pairs_hook=unique)


def write(path, raw):
    require(not path.is_symlink(), "symlink output")
    if path.is_file() and path.read_bytes() == raw:
        return False
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    os.replace(tmp.name, path)
    return True


def fields(row, required, optional="", structured=""):
    keys = set(required.split())
    require(
        type(row) is dict and keys <= row.keys() <= keys | set(optional.split()),
        "missing or unknown fields: " + required,
    )
    for key in row.keys() - set(structured.split()):
        val = row[key]
        require(
            type(val) is str
            and len(val) <= 3000
            and (key == "catalog" or val.strip())
            and not any(ord(c) < 32 for c in val),
            "invalid " + key,
        )


def identifier(value):
    require(
        type(value) is str and re.fullmatch("[a-z0-9][a-z0-9-]{0,79}", value),
        "invalid id",
    )
    return value


def records(items):
    require(type(items) is list and items, "expected nonempty array")
    result = {}
    for item in items:
        require(type(item) is dict, "invalid record")
        key = identifier(item.get("id"))
        require(key not in result, "duplicate " + key)
        result[key] = item
    return result


def pg_url(i):
    return f"https://www.gutenberg.org/cache/epub/{i}/pg{i}.txt"


def fingerprint(topic, sources):
    return digest(
        encode(
            [
                {k: v for k, v in topic.items() if k not in ("status", "review")},
                [sources[c["source"]] for c in topic["claims"]],
            ]
        )
    )


def validate(data, drafts=False):
    fields(data, "version sources topics", structured="version sources topics")
    require(type(data["version"]) is int and data["version"] == 1, "unsupported schema")
    sources, topics = records(data["sources"]), records(data["topics"])
    catalog = reviewed_catalog(HERE / "catalog.json")
    urls, hashes, claims, used = set(), set(), set(), set()
    for i, s in sources.items():
        fields(
            s, "id title tradition language url catalog quality rights scope", "sha256"
        )
        url = s["url"]
        p = urlsplit(url)
        require(
            p.scheme == "https"
            and re.fullmatch(r"[a-zA-Z0-9.-]+\.[A-Za-z]{2,}", p.netloc)
            and not re.search(r"[\s\\]|(?:^|/)\.\.(?:/|$)|%2e", url, re.I)
            and p.path.strip("/")
            and not p.hostname.endswith((".local", ".internal", ".localhost"))
            and not re.search(
                r"(?i)(token|password|api[_-]?key|credential|signature)=", p.query
            ),
            "unsafe or missing citation URL",
        )
        key = (p.netloc.lower(), p.path.rstrip("/"), p.query)
        require(key not in urls, "duplicate edition URL")
        urls.add(key)
        require(not s["catalog"] or s["catalog"] in catalog, "unknown catalog edition")
        if i.isdecimal():
            require(
                url == pg_url(i) and s["catalog"] == i and "sha256" in s,
                "Gutenberg edition mismatch",
            )
        if "sha256" in s:
            h = s["sha256"]
            require(
                re.fullmatch("[a-f0-9]{64}", h) and h not in hashes,
                "bad or duplicate edition digest",
            )
            hashes.add(h)
    for i, t in topics.items():
        fields(
            t,
            "id title category claims links tension exercise status",
            "review",
            "claims links",
        )
        links = t["links"]
        require(
            type(links) is list
            and all(identifier(x) in topics and x != i for x in links)
            and len(links) == len(set(links)),
            "broken topic links " + i,
        )
        evidence = records(t["claims"])
        require(
            len({identifier(c.get("source")) for c in evidence.values()}) >= 2,
            "compare two sources",
        )
        for k, c in evidence.items():
            fields(
                c,
                "id source anchor body confidence kind",
                "page line fragment lead",
                "page line",
            )
            require(
                k not in claims and c["source"] in sources,
                "duplicate claim or missing source",
            )
            claims.add(k)
            used.add(c["source"])
            require(
                c["kind"] in ("text", "study", "interpretation", "retelling")
                and c["confidence"] in ("low", "moderate", "high"),
                "bad interpretation metadata",
            )
            require(len(c.get("lead", "")) <= 300, "lead too long")
            for key in ("page", "line"):
                if key in c:
                    require(
                        type(c[key]) is int and 0 < c[key] <= 10000000,
                        "invalid locator",
                    )
            require(
                ("line" in c) == ("fragment" in c) == c["source"].isdecimal(),
                "line locator mismatch",
            )
            if "fragment" in c:
                require(len(c["fragment"].split()) <= 8, "locator too long")
        require(
            (drafts and t["status"] == "draft" and "review" not in t)
            or (
                t["status"] == "reviewed" and t.get("review") == fingerprint(t, sources)
            ),
            "needs human review: " + i,
        )
    require(used == sources.keys(), "unreferenced edition")
    require(len(encode(data)) <= LIMIT, "export too large")
    return sources, topics


def sync(directory, target, drafts=False):
    data = read(directory / NAME)
    validate(data, drafts)
    return write(target / NAME, encode(data))


class NoRedirect(HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def verify(s, citations, raw):
    require(digest(raw) == s["sha256"], "edition changed")
    lines = raw.decode("utf-8-sig").splitlines()
    for c in citations:
        if c["source"] == s["id"]:
            require(
                c["line"] <= len(lines)
                and c["fragment"] in " ".join(lines[c["line"] - 1].split()),
                "missing passage " + c["id"],
            )


def queue(state, question, parent="", depth=0):
    key = " ".join(question.casefold().split())
    require(0 < len(key) <= 300, "invalid question")
    if key not in state["jobs"] and depth <= 3 and len(state["jobs"]) < 500:
        state["jobs"][key] = dict(
            parent=parent, depth=depth, attempts=0, after=0, status="queued"
        )


def run(state, sources, topics, limit, online, save):
    catalog = reviewed_catalog(HERE / "catalog.json").values()
    citations = [c for t in topics.values() for c in t["claims"]]
    for key, job in list(state["jobs"].items()):
        if not limit:
            break
        if job["status"] != "queued" or job["after"] > time.time():
            continue
        limit -= 1
        words = set(re.findall(r"\w{4,}", key)) - set(
            "what when which does with from their that this".split()
        )

        def score(value):
            return len(words.intersection(re.findall(r"\w+", value.casefold())))

        def rank(t):
            return score(
                t["title"]
                + " "
                + t["category"]
                + " "
                + " ".join(
                    c["body"] + " " + sources[c["source"]]["tradition"]
                    for c in t["claims"]
                )
            )

        hits = sorted(filter(rank, topics.values()), key=rank, reverse=True)[:3]

        def match(b):
            return score(b["title"] + " " + b["author"] + " " + str(b["tags"]))

        candidates = sorted(filter(match, catalog), key=match, reverse=True)[:6]
        job["candidates"] = [(b["id"], b["title"], b["source"]) for b in candidates]
        job["topics"] = [t["id"] for t in hits]
        job.pop("error", None)
        job["attempts"] += 1
        job["status"] = "needs-reading"
        if hits:
            best = hits[0]
            job["reading"] = [
                dict(
                    claim=c["id"],
                    title=sources[c["source"]]["title"],
                    url=sources[c["source"]]["url"],
                    anchor=c["anchor"],
                )
                for c in best["claims"]
            ]
            for c in best["claims"]:
                if "lead" in c:
                    queue(state, c["lead"], c["id"], job["depth"] + 1)
            for i in best["links"][:2]:
                queue(state, topics[i]["title"], key, job["depth"] + 1)
            for c in best["claims"]:
                i = c["source"]
                if (
                    not online
                    or not i.isdecimal()
                    or state["visited"].get(i) == sources[i]["sha256"]
                ):
                    continue
                try:
                    with build_opener(NoRedirect).open(
                        pg_url(i), timeout=15
                    ) as response:
                        raw = response.read(LIMIT + 1)
                    verify(sources[i], citations, raw)
                    state["visited"][i] = digest(raw)
                    job["checked"] = i
                except (OSError, ValueError) as exc:
                    job["error"] = str(exc)[:160]
                    job["after"] = int(time.time()) + 60 * 2 ** job["attempts"]
                    job["status"] = "blocked" if job["attempts"] >= 3 else "queued"
                time.sleep(1)
                break
        state["log"].append(
            [int(time.time()), key, job["status"], job.get("error", "")]
        )
        save()
        print(json.dumps([key, job], ensure_ascii=False))


def main():
    os.umask(0o077)
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory", type=Path)
    subs = p.add_subparsers(dest="cmd", required=True)
    subs.add_parser("validate")
    subs.add_parser("index")
    subs.add_parser("plan")
    subs.add_parser("queue").add_argument("question")
    task = subs.add_parser("run")
    task.add_argument("--limit", type=int, choices=range(1, 6), default=2)
    task.add_argument("--online", action="store_true")
    local = subs.add_parser(
        "passage", help="Read one indexed section to stdout, without copying it"
    )
    local.add_argument("library", type=Path)
    local.add_argument("edition")
    local.add_argument("section", type=int)
    subs.add_parser("ingest").add_argument("packet", type=Path)
    subs.add_parser("reopen").add_argument("topic")
    subs.add_parser("review").add_argument("topic")
    subs.add_parser("check").add_argument("texts", type=Path)
    export = subs.add_parser("export")
    export.add_argument("target", type=Path)
    export.add_argument("--drafts", action="store_true")
    args = p.parse_args()
    root = args.directory
    data = read(root / NAME)
    if args.cmd == "reopen":
        for t in data["topics"]:
            if t["id"] == args.topic:
                t.pop("review", None)
                t["status"] = "draft"
    sources, topics = validate(data, True)
    if args.cmd == "reopen":
        require(args.topic in topics, "unknown topic")
        write(root / NAME, encode(data))
        return
    citations = [c for t in topics.values() for c in t["claims"]]
    if args.cmd == "passage":
        require(
            args.edition in {s["catalog"] for s in sources.values() if s["catalog"]}
            and args.section > 0,
            "expected linked catalog edition and positive section",
        )
        db = args.library / "search.db"
        require(db.is_file() and not db.is_symlink(), "missing local index")
        with closing(
            sqlite3.connect(db.resolve().as_uri() + "?mode=ro", uri=True)
        ) as conn:
            row = conn.execute(
                "SELECT body FROM page WHERE book=? AND part=?",
                (args.edition, args.section - 1),
            ).fetchone()
        require(row and row[0], "no text indexed for this section")
        print(row[0])
        return
    if args.cmd == "check":
        for i, s in sources.items():
            if i.isdecimal():
                file = args.texts / i
                require(
                    not file.is_symlink()
                    and file.is_file()
                    and file.stat().st_size <= LIMIT,
                    "invalid text",
                )
                verify(s, citations, file.read_bytes())
    elif args.cmd == "ingest":
        packet = read(args.packet)
        fields(packet, "sources topic", structured="sources topic")
        require(type(packet["topic"]) is dict, "expected topic")
        require(
            type(packet["sources"]) is list and packet["topic"]["status"] == "draft",
            "expected draft",
        )
        data["sources"].extend(packet["sources"])
        data["topics"].append(packet["topic"])
        validate(data, True)
        for c in packet["topic"]["claims"]:
            if c["source"].isdecimal():
                path = args.packet.parent / identifier(c["source"])
                require(
                    path.is_file()
                    and not path.is_symlink()
                    and path.stat().st_size <= LIMIT,
                    "supply verified text beside packet",
                )
                verify(records(data["sources"])[c["source"]], [c], path.read_bytes())
        write(root / NAME, encode(data))
        return
    elif args.cmd == "review":
        t = topics[identifier(args.topic)]
        print(encode([t, [sources[c["source"]] for c in t["claims"]]]).decode())
        require(
            input(
                "Checked passages, edition, rights, privacy and comparison? Type topic ID to approve: "
            )
            == t["id"],
            "cancelled",
        )
        t.update(status="reviewed", review=fingerprint(t, sources))
        validate(data, True)
        write(root / NAME, encode(data))
    elif args.cmd == "export":
        args.target.mkdir(exist_ok=True, parents=True)
        require(args.target.resolve() != root.resolve(), "use separate output")
        changed = sync(root, args.target, args.drafts)
        write_assets(args.target)
        print("Updated" if changed else "Corpus unchanged")
    elif args.cmd == "index":
        print(
            json.dumps(
                {i: [c["id"] for c in citations if c["source"] == i] for i in sources}
            )
        )
    elif args.cmd in ("queue", "plan", "run"):
        file = root / ".research.json"
        state = read(file) if file.exists() else dict(jobs={}, visited={}, log=[])

        def save():
            write(file, encode(state))

        if args.cmd == "queue":
            queue(state, args.question)
            save()
        elif args.cmd == "plan":
            print(encode(state).decode())
        else:
            run(state, sources, topics, args.limit, args.online, save)
        return
    print(
        len(topics),
        "topics,",
        len(sources),
        "sources,",
        len(citations),
        "claims,",
        sum(t["status"] == "draft" for t in topics.values()),
        "draft topics",
    )


if __name__ == "__main__":
    try:
        main()
    except (
        ValueError,
        KeyError,
        TypeError,
        OSError,
        RecursionError,
        sqlite3.Error,
    ) as e:
        raise SystemExit(str(e))
