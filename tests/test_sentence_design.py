"""Checks on indexing, blind fields, immutable baselines and shared verifiers."""
import json
import unittest
from unittest.mock import patch

from nq_200 import fingerprint, load
from nq_pilot.verify import messages
from nq_sentence import OUT
from nq_sentence.design import (PREV, assessment, lock_for, number, selection, source,
                                window)


class SourceSelection(unittest.TestCase):
    def test_strict_id(self):
        for r in ["", "1.", "0", "1 and 2", " 02", "-1", "١", "ID 1", "1\n2", "[]", "3"]:
            self.assertIsNone(number(r, 2), r)
        self.assertEqual(number("  2\n", 2), 2)
        self.assertEqual(number("12", 12), 12)

    def test_exact_substrings_at_edges(self):
        pos = [[0, 4], [5, 8], [10, 13], [14, 21]]
        self.assertEqual(window(pos, 1, 0), [0, 4])
        self.assertEqual(window(pos, 1, 1), [0, 8])
        self.assertEqual(window(pos, 4, 1), [10, 21])
        self.assertEqual(window(pos, 3, 1), [5, 21])
        self.assertEqual(window([[2, 7]], 1, 1), [2, 7])
        for i in [True, 0, -1, 5, None]:
            with self.assertRaises(ValueError):
                window(pos, i, 1)

    def test_selector_packets_are_fixed(self):
        for model, expected, unique in (("3b", 136, 150), ("7b", 117, 124)):
            src = source(model)
            cases, q, docs, old = src
            jobs, links = selection(src)
            stage = "select" + model[0]
            self.assertEqual(load(OUT / f"{stage}-lock.json"), lock_for(stage, jobs, links))
            self.assertEqual(len(jobs), unique)
            self.assertEqual(sum(k.startswith("main/") for k in links), expected)
            self.assertTrue(all(not k.startswith("empty/") for k in links))
            for name, loc in links.items():
                raw = json.loads(jobs[loc["uid"]][1]["content"])
                row = cases[name]
                doc = docs[row["pid"]]
                self.assertEqual(raw, dict(question=q[name.split("/")[1]], article=doc["title"],
                    proposed_answer=row["answer"], sentences=[
                        dict(id=i, sentence=doc["body"][a:b])
                        for i, (a, b) in enumerate(loc["spans"], 1)]))
                self.assertIn(row["judge"], old)

    def test_no_default_or_fallback_after_bad_id(self):
        text = "North . South ."
        card = dict(question="Where?", answer="South", title="Site")
        uid = fingerprint(messages(card, text))[:20]
        src = ({"main/x": dict(pid="p", judge=uid, status="answer", answer="South")},
               {"x": "Where?"}, {"p": dict(title="Site", body=text)}, {uid: {"raw": "S"}})
        packet, links = selection(src)
        selector, = packet
        for raw in ("0", "1", "2"):
            jobs, index = assessment(src, links, {selector: {"raw": raw}})
            views = index["main/x"]["views"]
            self.assertEqual(views["paragraph"], dict(uid=uid, cached=True, offsets=[0, len(text)]))
            if raw == "0":
                self.assertEqual(set(views), {"paragraph"})
                self.assertEqual(jobs, {})
            else:
                self.assertEqual(views["neighbors"], views["paragraph"])
                self.assertEqual(len(jobs), 1)
                job = jobs[views["sentence"]["uid"]]
                evidence = text.split(" .")[0] + " ." if raw == "1" else "South ."
                self.assertEqual(job, messages(card, evidence))

    def test_changed_archive_rejected(self):
        with patch("nq_sentence.design.snapshot", return_value={"key.json": "wrong"}):
            with self.assertRaisesRegex(ValueError, "Changed experiment 4"):
                source("3b")
