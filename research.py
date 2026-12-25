"""Anchor-private study store. Only the CLI accepts filesystem arguments."""

import argparse
from contextlib import closing
from copy import deepcopy
from datetime import datetime, timezone
import json
from pathlib import Path
import secrets
import sqlite3
import time

import study
from study import require, identifier, encode, validate

AGENT = {
    "pending": {},
    "claim": {"job": "string", "revision": "integer"},
    "checkpoint": {"job": "string", "revision": "integer", "progress": "string"},
    "ingest": {"job": "string", "revision": "integer", "result": "object"},
    "complete": {"job": "string", "revision": "integer"},
    "fail": {"job": "string", "revision": "integer", "reason": "string"},
}
OWNER = {
    "share": {"title", "category", "parent", "context"},
    "create": {"title", "category", "parent"},
    "queue": {"topic", "limit"},
    "resume": {"job"},
    "review": {"topic"},
    "reopen": {"topic"},
}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def text(s, limit=300):
    require(
        type(s) is str
        and 0 < len(s.strip()) <= limit
        and all(c.isprintable() for c in s),
        "invalid text",
    )
    return s.strip()


def check_revision(actual, expected):
    require(
        type(expected) is int and actual == expected, "Conflict. Reload before editing."
    )


def lookup(items, key):
    return {x["id"]: x for x in items}[identifier(key)]


def fresh():
    return dict(
        revision=0,
        graph=dict(version=1, sources=[], topics=[]),
        questions=[],
        jobs=[],
        imports=[],
    )


def merge(state, graph, drafts):
    validate(graph, drafts)
    stamp = study.digest(encode(graph))
    if stamp in state["imports"]:
        return False
    target = state["graph"]
    for key in ("sources", "topics"):
        entries = {x["id"]: x for x in target[key]}
        for entry in deepcopy(graph[key]):
            i = entry["id"]
            if i in entries:
                old = entries[i]
                # A newer seed can extend an untouched draft, never replace a reading.
                if (
                    key == "topics"
                    and old != entry
                    and old["status"] == entry["status"] == "draft"
                ):
                    additive = (
                        all(old[k] == entry[k] for k in ("title", "category"))
                        and all(
                            entry[k].startswith(old[k]) for k in ("tension", "exercise")
                        )
                        and all(
                            entry[k][: len(old[k])] == old[k]
                            for k in ("claims", "links")
                        )
                        and not any(j["topic"] == i for j in state["jobs"])
                    )
                    if additive:
                        old.update(entry)
                require(
                    entries[i] == entry,
                    "Import conflict in " + key + " " + i + ". Existing work retained.",
                )
            else:
                if key == "topics":
                    require(
                        all(q["id"] != i for q in state["questions"]),
                        "draft ID conflict",
                    )
                target[key].append(entry)
    validate(target, True)
    state["imports"].append(stamp)
    return True


def validate_board(board, graph):
    require(type(board) is dict and set(board) == {"nodes", "edges"}, "invalid board")
    nodes, edges = board["nodes"], board["edges"]
    require(
        type(nodes) is list
        and type(edges) is list
        and len(nodes) <= 300
        and len(edges) <= 600,
        "invalid canvas size",
    )
    refs = {""}
    for t in graph["topics"]:
        refs.add("topic/" + t["id"])
        refs.update("claim/" + c["id"] for c in t["claims"])
    ids = set()
    for n in nodes:
        require(
            type(n) is dict and set(n) == {"id", "x", "y", "title", "notes", "ref"},
            "invalid node",
        )
        require(
            identifier(n["id"]) not in ids and n["ref"] in refs,
            "duplicate or broken node",
        )
        ids.add(n["id"])
        require(
            all(type(n[k]) in (int, float) and abs(n[k]) <= 50000 for k in ("x", "y")),
            "bad position",
        )
        for k, size in (("title", 140), ("notes", 4000)):
            require(type(n[k]) is str and len(n[k]) <= size, "invalid node content")
    pairs = set()
    for e in edges:
        require(type(e) is dict and set(e) == {"from", "to", "label"}, "bad edge")
        pair = (e["from"], e["to"])
        require(
            pair not in pairs and pair[0] != pair[1] and set(pair) <= ids,
            "duplicate or broken edge",
        )
        pairs.add(pair)
        require(type(e["label"]) is str and len(e["label"]) <= 80, "invalid label")
    require(len(encode(board)) <= 1024**2, "canvas exceeds 1 MiB")


def apply_result(state, job, result):
    """Append evidence. Validating a checkpoint uses a disposable state copy."""
    require(
        type(result) is dict
        and set(result) == {"sources", "claims", "links", "tension", "exercise"},
        "invalid result keys",
    )
    require(
        all(type(result[k]) is list for k in ("sources", "claims", "links")),
        "expected arrays",
    )
    require(
        0 < len(result["claims"]) <= job["limit"]
        and len(result["sources"]) <= job["limit"]
        and len(result["links"]) <= 8,
        "pass limit exceeded",
    )
    g = state["graph"]
    i = job["topic"]
    existing = next((t for t in g["topics"] if t["id"] == i), None)
    if existing:
        t = existing
        require(study.digest(encode(t)) == job["base"], "Topic changed during pass")
    else:
        q = lookup(state["questions"], i)
        t = dict(
            id=i,
            title=q["title"],
            category=q["category"],
            links=[q["parent"]] if q["parent"] else [],
            claims=[],
        )
        state["questions"].remove(q)
        g["topics"].append(t)
    before = deepcopy(existing)
    g["sources"].extend(result["sources"])
    t["claims"].extend(result["claims"])
    t["links"].extend(x for x in result["links"] if x not in t["links"])
    require(len(set(result["links"])) == len(result["links"]), "duplicate links")
    t.update(tension=result["tension"], exercise=result["exercise"], status="draft")
    t.pop("review", None)
    sources, _ = validate(g, True)
    seen = set()
    for c in t["claims"]:
        key = (
            c["source"],
            c["anchor"].strip().casefold(),
            c["body"].strip().casefold(),
        )
        require(key not in seen, "duplicate passage finding")
        seen.add(key)
    for c in result["claims"]:
        require(
            len(c["anchor"].strip()) >= 3
            and c["anchor"].lower() not in ("unknown", "n/a", "tbd")
            and len(c["body"].strip()) >= 12,
            "provide a specific passage and reading",
        )
    return before


def change(state, op, a, actor):
    graph = state["graph"]
    items = graph["topics"] + state["questions"]
    if op in OWNER:
        require(set(a) == OWNER[op] | {"revision"}, "unexpected arguments")
        check_revision(state["revision"], a["revision"])
    else:
        require(op in AGENT and set(a) == set(AGENT[op]), "unknown action or arguments")
    if op in ("create", "share"):
        if a["parent"]:
            lookup(graph["topics"], a["parent"])
        else:
            require(a["parent"] == "", "bad parent")
        q = dict(
            id="q-" + secrets.token_hex(6),
            title=text(a["title"]),
            category=text(a["category"], 70),
            parent=a["parent"],
            created=now(),
        )
        if op == "share":
            q["context"] = a["context"]
        state["questions"].append(q)
        return q
    if op == "queue":
        topic = lookup(items, a["topic"])
        minimum = 1 if "claims" in topic else 2
        require(
            type(a["limit"]) is int and minimum <= a["limit"] <= 5,
            "new questions need two sources, maximum five",
        )
        require(
            not any(
                j["topic"] == topic["id"]
                and j["status"] in ("queued", "running", "failed")
                for j in state["jobs"]
            ),
            "Resume the existing pass",
        )
        job = dict(
            id="p-" + secrets.token_hex(6),
            topic=topic["id"],
            title=topic["title"],
            limit=a["limit"],
            status="queued",
            created=now(),
            revision=0,
            base=study.digest(encode(topic)),
            checkpoints=[],
        )
        if topic.get("context"):
            job["context"] = topic["context"]
        state["jobs"].append(job)
    elif op in ("review", "reopen"):
        t = lookup(graph["topics"], a["topic"])
        require(
            not any(
                j["topic"] == t["id"] and j["status"] != "completed"
                for j in state["jobs"]
            ),
            "Finish the pass first",
        )
        if op == "review":
            t.update(
                status="reviewed",
                review=study.fingerprint(t, study.records(graph["sources"])),
            )
        else:
            t.update(status="draft")
            t.pop("review", None)
        validate(graph, True)
        return dict(topic=t["id"], status=t["status"], digest=study.digest(encode(t)))
    else:
        job = lookup(state["jobs"], a["job"])
        if op == "resume":
            require(job["status"] in ("running", "failed"), "not resumable")
            job.update(status="queued", worker="")
            job.pop("reason", None)
        else:
            check_revision(job["revision"], a["revision"])
            if op == "claim":
                require(job["status"] == "queued", "job already claimed")
                job.update(status="running", worker=actor)
            else:
                require(
                    job["status"] == "running" and job["worker"] == actor,
                    "wrong worker or status",
                )
                if op == "checkpoint":
                    require(len(job["checkpoints"]) < 50, "checkpoint limit")
                    job["checkpoints"].append(
                        dict(at=now(), actor=actor, progress=text(a["progress"], 1000))
                    )
                elif op == "fail":
                    job.update(status="failed", reason=text(a["reason"], 500))
                elif op == "ingest":
                    require(len(encode(a["result"])) < 60000, "packet too large")
                    apply_result(deepcopy(state), job, a["result"])
                    job["result"] = a["result"]
                elif op == "complete":
                    require("result" in job, "ingest findings first")
                    job["before"] = apply_result(state, job, job["result"])
                    job.update(status="completed", completed=now())
    job.update(updated=now(), revision=job["revision"] + 1)
    out = {k: job[k] for k in ("id", "revision", "status", "topic", "limit")}
    if op == "claim":
        topic = lookup(items, job["topic"])
        out.update(
            question=topic,
            checkpoints=job["checkpoints"],
            result=job.get("result"),
            sources=[
                s
                for s in graph["sources"]
                if s["id"] in {c["source"] for c in topic.get("claims", [])}
            ],
        )
    return out


def transact(root, op, args, actor="owner", legacy=None):
    root = Path(root) / "study"
    require(type(args) is dict, "expected JSON object")
    require(not root.is_symlink(), "unsafe study directory")
    root.mkdir(parents=True, exist_ok=True, mode=0o700)
    file = root / "study.sqlite"
    require(not file.is_symlink(), "unsafe store")
    with closing(sqlite3.connect(file, timeout=8)) as db, db:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS doc (name TEXT PRIMARY KEY, body TEXT)")
        db.execute(
            "CREATE TABLE IF NOT EXISTS history (rev INTEGER PRIMARY KEY, at TEXT, actor TEXT, op TEXT, changes TEXT)"
        )

        def get(name, default):
            row = db.execute("SELECT body FROM doc WHERE name=?", (name,)).fetchone()
            return json.loads(row[0]) if row else default

        def put(name, value):
            db.execute(
                "INSERT OR REPLACE INTO doc VALUES (?,?)",
                (name, json.dumps(value, ensure_ascii=False, allow_nan=False)),
            )

        state = get("state", fresh())

        def record(name, detail):
            state["revision"] += 1
            db.execute(
                "INSERT INTO history VALUES (?,?,?,?,?)",
                (state["revision"], now(), actor, name, json.dumps(detail)),
            )
            put("state", state)

        if not state["revision"] and legacy and legacy.is_file():
            merge(state, study.read(legacy), True)
            record("migration", {"digest": state["imports"][-1]})
        if op in ("board", "save"):
            canvas = get("board", dict(revision=0, nodes=[], edges=[]))
            if op == "board":
                return canvas
            require(set(args) == {"revision", "board"}, "bad save")
            check_revision(canvas["revision"], args["revision"])
            validate_board(args["board"], state["graph"])
            rev = canvas["revision"] + 1
            put("board", dict(args["board"], revision=rev))
            return {"revision": rev}
        if op == "state":
            history = [
                dict(
                    zip(
                        ("revision", "at", "actor", "op", "changes"),
                        (*row[:4], json.loads(row[4])),
                    )
                )
                for row in db.execute(
                    "SELECT * FROM history ORDER BY rev DESC LIMIT 200"
                )
            ]
            return dict(state, history=history)
        if op == "pending":
            require(args == {}, "no arguments")
            return {
                "jobs": [
                    {
                        k: j[k]
                        for k in (
                            "id",
                            "title",
                            "topic",
                            "revision",
                            "limit",
                            "created",
                        )
                    }
                    for j in state["jobs"]
                    if j["status"] == "queued"
                ][:50]
            }
        if op == "import":
            if not merge(state, args["graph"], args["drafts"]):
                return {"changed": False}
            record(
                "import",
                dict(digest=state["imports"][-1], topics=len(args["graph"]["topics"])),
            )
            return {"changed": True}
        if op == "share":
            require(set(args) == {"box", "canvasRevision", "revision"}, "invalid share")
            canvas = get("board", None)
            check_revision(canvas["revision"], args["canvasRevision"])
            n = lookup(canvas["nodes"], args["box"])
            context = []
            for edge in canvas["edges"]:
                if edge["from"] == n["id"]:
                    b = lookup(canvas["nodes"], edge["to"])
                    context.append(
                        dict(label=edge["label"], title=b["title"], ref=b["ref"])
                    )
            require(len(context) <= 12, "share up to 12 outgoing edges")
            args = dict(
                revision=args["revision"],
                title=n["title"],
                category="Canvas",
                parent=n["ref"][6:] if n["ref"].startswith("topic/") else "",
                context=dict(ref=n["ref"], edges=context),
            )
        out = change(state, op, args, actor)
        detail = {
            k: v
            for k, v in out.items()
            if k not in ("question", "sources", "result", "checkpoints")
        }
        if op in ("ingest", "checkpoint", "fail"):
            detail.update(
                {k: v for k, v in args.items() if k not in ("job", "revision")}
            )
        record(op, detail)
        return out


def cli(root, legacy, argv):
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument(
        "command",
        choices=["state", "import", "export", "verify-online", *OWNER, *AGENT],
    )
    p.add_argument(
        "value",
        nargs="?",
        default="{}",
        help="JSON object, - for stdin, or import/export path",
    )
    p.add_argument("--drafts", action="store_true")
    opt = p.parse_args(argv)

    def call(op, args):
        return transact(root, op, args, "local-cli", legacy)

    if opt.command == "import":
        path = Path(opt.value).expanduser()
        result = call(
            "import",
            dict(
                graph=study.read(path / study.NAME if path.is_dir() else path),
                drafts=opt.drafts,
            ),
        )
    elif opt.command == "export":
        directory = Path(opt.value).expanduser()
        require(
            opt.value != "{}" and not directory.exists(),
            "choose a new export directory",
        )
        graph = call("state", {})["graph"]
        validate(graph, opt.drafts)
        directory.mkdir(mode=0o700)
        study.write(directory / study.NAME, encode(graph))
        for name in study.ASSETS:
            study.write(directory / name, (study.HERE / name).read_bytes())
        result = {"exported": len(graph["topics"])}
    elif opt.command == "verify-online":
        graph = call("state", {})["graph"]
        i = identifier(opt.value)
        require(i.isdecimal(), "only pinned Gutenberg IDs")
        source = lookup(graph["sources"], i)
        import fcntl

        lockfile = root / "study" / "network.lock"
        require(not lockfile.is_symlink(), "invalid lock")
        with lockfile.open("a+") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            lock.seek(0)
            require(
                time.time() >= float(lock.read() or 0),
                "Wait before another verification",
            )
            lock.seek(0)
            lock.truncate()
            lock.write(str(time.time() + 60))
            lock.flush()
            with study.build_opener(study.NoRedirect).open(
                study.pg_url(i), timeout=15
            ) as response:
                study.verify(
                    source,
                    [c for t in graph["topics"] for c in t["claims"]],
                    response.read(study.LIMIT + 1),
                )
        result = {"checked": i, "sha256": source["sha256"]}
    else:
        import sys

        raw = sys.stdin.buffer.read(65537) if opt.value == "-" else opt.value.encode()
        require(len(raw) <= 65536, "payload too large")
        result = call(opt.command, json.loads(raw, object_pairs_hook=study.unique))
    print(json.dumps(result, ensure_ascii=False))
