"""Only invented claims and fixtures belong in this file."""

from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import study


def fixture():
    sources = [
        dict(
            id=i,
            title="Fixture " + i,
            tradition="Imagined",
            language="English",
            quality="Digital",
            rights="Synthetic",
            scope="Paragraph",
            catalog="",
            url="https://example.org/" + i,
        )
        for i in ("red", "blue")
    ]
    topics = []
    for i, other in [("ink", "paper"), ("paper", "ink")]:
        claims = [
            dict(
                id=i + "-" + s["id"],
                source=s["id"],
                anchor="Paragraph one",
                body="Reading " + i,
                confidence="low",
                kind="text",
            )
            for s in sources
        ]
        topics.append(
            dict(
                id=i,
                category="Craft",
                title="Study " + i,
                claims=claims,
                links=[other],
                status="draft",
                tension="Different colors",
                exercise="Compare the pigments",
            )
        )
    return dict(version=1, sources=sources, topics=topics)


class Study(unittest.TestCase):
    def test_existing_citation_survives_acquisition_hold(self):
        data = fixture()
        data["sources"][0]["catalog"] = "on-hold"
        with patch.dict(study.HELD, {"on-hold": {"hold": True}}):
            sources, _ = study.validate(data, True)
            self.assertEqual(sources["red"]["catalog"], "on-hold")
        with self.assertRaisesRegex(ValueError, "unknown catalog edition"):
            study.validate(data, True)

    def test_reject(self):
        for field, val in [
            ("id", "../other"),
            ("url", "javascript:bad"),
            ("url", "https://u:p@example.org/a"),
            ("url", "https://example.org/%2e%2e/data"),
            ("url", "https://example.org/blue"),
            ("catalog", "private-thing"),
            ("id", "blue"),
            ("notes", "personal"),
        ]:
            d = fixture()
            d["sources"][0][field] = val
            with self.assertRaises(ValueError):
                study.validate(d, True)
        for field, val in [
            ("anchor", ""),
            ("source", "absent"),
            ("page", -1),
            ("kind", "fact"),
            ("id", "paper-blue"),
        ]:
            d = fixture()
            d["topics"][0]["claims"][0][field] = val
            with self.assertRaises(ValueError):
                study.validate(d, True)
        with self.assertRaises(ValueError):
            study.unique([("id", "1"), ("id", "2")])

    def test_review(self):
        d = fixture()
        with self.assertRaises(ValueError):
            study.validate(d)
        for t in d["topics"]:
            t.update(
                status="reviewed",
                review=study.fingerprint(t, study.records(d["sources"])),
            )
        study.validate(d)
        d["sources"][0]["title"] = "Changed"
        with self.assertRaises(ValueError):
            study.validate(d, True)

    def test_incremental(self):
        with TemporaryDirectory() as src, TemporaryDirectory() as dst:
            root, target = Path(src), Path(dst)
            data = fixture()
            f = root / study.NAME
            (root / "notes.txt").write_text("private")
            study.write(f, study.encode(data))
            self.assertTrue(study.sync(root, target, True))
            self.assertFalse(study.sync(root, target, True))
            t = deepcopy(data["topics"][0])
            t.update(id="third", title="Third")
            for c in t["claims"]:
                c["id"] = "third-" + c["source"]
            data["topics"].append(t)
            data["topics"][1]["title"] = "Updated"
            study.write(f, study.encode(data))
            self.assertTrue(study.sync(root, target, True))
            self.assertEqual([target / study.NAME], list(target.iterdir()))
            f.write_text("{")
            with self.assertRaises(ValueError):
                study.sync(root, target, True)
            self.assertEqual(data, study.read(target / study.NAME))
            f.unlink()
            f.symlink_to(root / "notes.txt")
            with self.assertRaises(ValueError):
                study.sync(root, target, True)

    def test_worker(self):
        state = dict(jobs={}, visited={}, log=[])
        study.queue(state, "paper")
        study.queue(state, " Paper ")
        study.queue(state, "deep", depth=4)
        self.assertEqual(len(state["jobs"]), 1)
        s, t = study.validate(fixture(), True)
        with patch("study.build_opener") as network, patch("builtins.print"):
            study.run(state, s, t, 1, False, lambda: None)
            network.assert_not_called()
        self.assertEqual(len(state["jobs"]), 2)
        self.assertEqual(len(state["log"]), 1)
        raw = b"line one\nline two"
        source = dict(id="1", sha256=study.digest(raw))
        c = dict(id="1-a", source="1", line=2, fragment="line two")
        study.verify(source, [c], raw)
        with self.assertRaises(ValueError):
            study.verify(source, [c], raw + b"!")
        with self.assertRaises(ValueError):
            study.verify(source, [dict(c, line=1)], raw)
