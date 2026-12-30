"""Offline evidence audit invariants. No model, network or parquet dependency."""

import json
import unittest
from collections import Counter

from nq_pilot import contains, read
from nq_pilot.score import (check_panel, held_out, load_audit, rankings, reader_predictions,
                            replay)
from nq_pilot.verify import messages


class EvidencePilot(unittest.TestCase):
    def setUp(self):
        self.inputs = read("inputs.json")
        self.refs = read("references.json")
        self.audit = load_audit()
        self.raw = read("reader.json")
        self.key = next(iter(self.inputs))
        self.case = self.inputs[self.key]
        self.pid, self.text = next(iter(self.case["passages"].items()))

    def test_exact_replay(self):
        actual = replay(self.inputs, self.refs, self.audit, self.raw)
        for name, obj in actual.items():
            self.assertEqual(read(name), obj)
        self.assertEqual(len(self.raw["results"]), 80)
        self.assertEqual(Counter(self.audit.values()), {"S": 22, "N": 31, "U": 7})
        self.assertEqual(len(set(r["url"] for r in self.refs.values())), 20)

    def test_reference_votes_exclude_anchor_and_nulls(self):
        self.assertEqual(held_out([2, 2, -1, -1, -1]), set())
        self.assertEqual(held_out([2, 1, 0, 1, 0]), {0, 1})
        self.assertEqual(held_out([0, 1, 0, 1, 8]), {1})

    def test_unavailable_and_missing_reference_are_distinct(self):
        pairs = read("pairs.json")
        self.assertEqual(len({p["case"] for p in pairs if p["held"] is None}), 1)
        self.assertEqual(len({p["case"] for p in pairs
                              if p["held"] is False and not p["reachable"]}), 1)

    def test_blind_messages_and_ranking(self):
        case = dict(self.case, **self.refs[self.key], audit=self.audit)
        self.assertEqual(messages(case, self.text), messages(self.case, self.text))
        self.assertEqual(rankings(case), rankings(self.case))
        self.assertEqual(json.loads(messages(case, "")[1]["content"]),
                         dict(question=case["question"], proposed_answer=case["answer"],
                              article="", paragraph=""))
        self.assertEqual(json.loads(messages(case, self.text)[1]["content"]),
                         dict(question=case["question"], proposed_answer=case["answer"],
                              article=case["title"], paragraph=self.text))

    def test_bad_raw_fails_closed(self):
        key = f"{self.key}/{self.pid}"
        self.raw["results"][key]["raw"] = "S or U"
        self.assertEqual(reader_predictions(self.inputs, self.raw)[key], "invalid")
        self.raw["results"][key]["messages_sha256"] = "stale"
        with self.assertRaisesRegex(ValueError, "Stale prompt"):
            reader_predictions(self.inputs, self.raw)
        del self.raw["results"][key]
        with self.assertRaisesRegex(ValueError, "observations"):
            reader_predictions(self.inputs, self.raw)

    def test_changed_text_fails_both_checks(self):
        self.case["passages"][self.pid] += "!"
        with self.assertRaisesRegex(ValueError, "Passage changed"):
            check_panel(self.inputs, self.refs, self.audit)
        with self.assertRaisesRegex(ValueError, "Stale reader inputs"):
            reader_predictions(self.inputs, self.raw)

    def test_unscored_locator_tampering_fails_offline(self):
        self.refs[self.key]["locators"][self.pid]["tokens"] = [-1, -1]
        with self.assertRaisesRegex(ValueError, "Reference key differs"):
            replay(self.inputs, self.refs, self.audit, self.raw)

    def test_adjacent_is_a_location_not_an_evidence_label(self):
        adj = [p for p in read("pairs.json") if p["role"] == "adjacent"]
        self.assertEqual(Counter(p["audit"] for p in adj), {"N": 17, "S": 3})
        locs = self.refs[self.key]["locators"].values()
        by_role = {p["role"]: p for p in locs}
        by_role["adjacent"]["section"] = by_role["original"]["section"]
        with self.assertRaisesRegex(ValueError, "nonadjacent"):
            check_panel(self.inputs, self.refs, self.audit)

    def test_tokens_and_paraphrase(self):
        self.assertTrue(contains("May 31 , 2012 .", "May 31, 2012"))
        self.assertFalse(contains("2012", "12"))
        pairs = {p["passage"]: p for p in read("pairs.json")}
        self.assertEqual((pairs["791a0377"]["mention"], pairs["791a0377"]["audit"]), ("S", "N"))
        self.assertEqual((pairs["b54f5e42"]["mention"], pairs["b54f5e42"]["audit"]), ("N", "S"))

    def test_question_and_article_leak_checks(self):
        self.case["question"] = self.case["answer"]
        with self.assertRaisesRegex(ValueError, "Answer in question"):
            check_panel(self.inputs, self.refs, self.audit)
        self.case["title"] = list(self.inputs.values())[1]["title"].upper()
        with self.assertRaisesRegex(ValueError, "Repeated title"):
            check_panel(self.inputs, self.refs, self.audit)
