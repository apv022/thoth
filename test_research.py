"""Tests of the private state machine, using only synthetic data."""

from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import json
import tempfile
import unittest
from test_study import fixture
from research import transact, AGENT


class Research(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.root = Path(folder.name)
        self.data = fixture()
        self.packet = dict(
            sources=[],
            claims=deepcopy(self.data["topics"][0]["claims"]),
            tension="Compare pigments",
            exercise="Look closely",
            links=["ink"],
        )
        for c in self.packet["claims"]:
            c.update(
                id="new-" + c["id"], body="The fixture mentions a color " + c["source"]
            )

    def do(self, op, actor="owner", **a):
        return transact(self.root, op, a, actor)

    def state(self):
        return self.do("state")

    def queue(self):
        self.do("import", graph=self.data, drafts=True)
        q = self.do(
            "create", title="Why color?", category="Ink", parent="ink", revision=1
        )
        return self.do("queue", topic=q["id"], limit=2, revision=2)["id"]

    def test_resume_staging_review(self):
        job = self.queue()
        self.do("claim", "agent", job=job, revision=1)
        self.do(
            "checkpoint", "agent", job=job, revision=2, progress="notes about reading"
        )
        self.do("fail", "agent", job=job, revision=3, reason="interrupted")
        self.do("resume", job=job, revision=self.state()["revision"])
        j = self.do("claim", "other", job=job, revision=5)
        self.assertEqual(len(j["checkpoints"]), 1)
        with self.assertRaises(ValueError):
            self.do("ingest", "agent", job=job, revision=6, result=self.packet)
        self.do("ingest", "other", job=job, revision=6, result=self.packet)
        self.assertEqual(len(self.state()["graph"]["topics"]), 2)
        self.do("complete", "other", job=job, revision=7)
        self.assertEqual(self.state()["jobs"][0]["status"], "completed")
        with self.assertRaises(ValueError):
            self.do("complete", "other", job=job, revision=7)
        state = self.state()
        self.assertEqual(len(state["graph"]["topics"]), 3)
        self.do("review", topic=j["topic"], revision=state["revision"])
        self.assertEqual(self.state()["graph"]["topics"][-1]["status"], "reviewed")
        self.assertFalse(self.do("import", graph=self.data, drafts=True)["changed"])
        self.assertEqual(self.state()["history"][0]["op"], "review")

    def test_hostile_results(self):
        job = self.queue()
        self.do("claim", "agent", job=job, revision=1)
        for key, value in [
            ("source", "unknown"),
            ("id", "../outside"),
            ("anchor", ""),
            ("anchor", "TBD"),
            ("raw", "text"),
            ("page", 0),
        ]:
            packet = deepcopy(self.packet)
            packet["claims"][0][key] = value
            with self.assertRaises(ValueError):
                self.do("ingest", "agent", job=job, revision=2, result=packet)
        for url in [
            "http://example.org/file",
            "https://example.org/p?token=secrets",
            "file:///tmp/raw",
            "https://u:p@example.org/p",
        ]:
            packet = deepcopy(self.packet)
            packet["sources"] = [dict(self.data["sources"][0], id="gold", url=url)]
            packet["claims"][0]["source"] = "gold"
            with self.assertRaises(ValueError):
                self.do("ingest", "agent", job=job, revision=2, result=packet)
        self.assertEqual(self.state()["jobs"][0]["revision"], 2)
        self.assertFalse(
            set(AGENT) & {"review", "save", "state", "import", "export", "create"}
        )

    def test_isolation_and_concurrency(self):
        job = self.queue()

        def race(actor):
            try:
                return self.do("claim", actor, job=job, revision=1)
            except ValueError:
                return None

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sum(bool(v) for v in pool.map(race, ["a", "b"])), 1)
        board = dict(
            nodes=[
                dict(
                    id="a",
                    x=0,
                    y=50,
                    ref="claim/ink-red",
                    title="Idea",
                    notes="private sample",
                )
            ],
            edges=[],
        )
        self.do("save", revision=0, board=board)
        with self.assertRaises(ValueError):
            self.do("save", revision=0, board=board)
        with self.assertRaises(ValueError):
            self.do(
                "save",
                revision=1,
                board=dict(board, edges=[{"from": "a", "to": "b", "label": "broken"}]),
            )
        self.do("share", box="a", canvasRevision=1, revision=self.state()["revision"])
        self.assertNotIn("private sample", json.dumps(self.state()))
        self.assertEqual(self.do("board")["nodes"], board["nodes"])
        self.assertEqual((self.root / "study").stat().st_mode & 0o077, 0)

    def test_import_and_conflicts(self):
        path = self.root / "wireframes.json"
        path.write_text(json.dumps(self.data))
        state = transact(self.root, "state", {}, legacy=path)
        self.assertEqual(state["revision"], 1)
        updated = deepcopy(self.data)
        updated["topics"][0]["exercise"] += " Check again."
        self.do("import", graph=updated, drafts=True)
        bad = deepcopy(updated)
        bad["topics"][0]["claims"][0]["body"] = "replacement"
        with self.assertRaises(ValueError):
            self.do("import", graph=bad, drafts=True)
        self.assertEqual(self.state()["graph"], updated)
        self.assertEqual(json.loads(path.read_text()), self.data)
        with self.assertRaises(ValueError):
            self.do("create", title="X", category="X", parent="", revision=1)

    def test_empty_install(self):
        q = self.do(
            "create", title="What is color?", category="Ink", parent="", revision=0
        )
        with self.assertRaises(ValueError):
            self.do("queue", topic=q["id"], limit=1, revision=1)
        job = self.do("queue", topic=q["id"], limit=2, revision=1)["id"]
        self.do("claim", job=job, revision=1)
        self.do(
            "ingest",
            job=job,
            revision=2,
            result=dict(self.packet, sources=self.data["sources"], links=[]),
        )
        self.do("complete", job=job, revision=3)
        self.assertEqual(len(self.state()["graph"]["topics"]), 1)
