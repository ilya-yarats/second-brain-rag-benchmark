import unittest
from unittest.mock import patch

from nq_sentence.score import compare_views, decision, evaluate, matched_volume


class SentenceScoring(unittest.TestCase):
    def test_release_requires_a_valid_proposal_and_verdict(self):
        for arm in ("sentence", "neighbors", "paragraph"):
            for raw in ("broken", "unknown", "malformed"):
                self.assertEqual(decision(raw, arm, "S"), raw)
            self.assertEqual(decision("answer", arm, "S"), "delivered")
            for raw in (None, "N", "U", "invalid"):
                self.assertNotEqual(decision("answer", arm, raw), "delivered")
        self.assertEqual(decision("answer", "base", None), "delivered")

    def test_distinct_scopes_and_reused_decision(self):
        doc = dict(title="Here", locators=[dict(url="site", candidate=2, title="Here")])
        source = ({"main/k": dict(status="answer", answer="Z", pid="p", uid="g", truncated=False)},
                  {"k": "Where?"}, {"p": doc}, {"old": {"raw": "S"}})
        views = {"paragraph": dict(uid="old", cached=True, offsets=[0, 14]),
                 "neighbors": dict(uid="old", cached=True, offsets=[0, 14]),
                 "sentence": dict(uid="new", cached=False, offsets=[0, 6])}
        links = {"main/k": dict(cards={"paragraph": "p", "neighbors": "p", "sentence": "s"},
                                pid="p", uid="j", spans=[[0, 6], [7, 14]])}
        data = (source, links, {"j": {"raw": "1"}}, {"new": []},
                {"main/k": dict(choice=1, views=views)}, {})
        keys = {"k": dict(answer="z", url="site", group="clear", locations=[2])}
        with patch("nq_sentence.score.outputs", return_value={"new": {"raw": "S"}}):
            rows, _ = evaluate("3b", data, keys, {"s": {"label": "N"}, "p": {"label": "S"}})
        self.assertTrue(all(r["accepted"] and r["benefit"] for r in rows))
        self.assertEqual([r["excerpt"] for r in rows], ["S", "N", "S", "S"])
        a, b = [{"k": r} for r in rows[1:3]]
        self.assertEqual(compare_views(a, b)["support_flips"], {"NS": 1})
        self.assertEqual(compare_views(b, b)["identical"], 1)
        altered = {"k": dict(b["k"], verdict="N")}
        with self.assertRaisesRegex(ValueError, "Identical view"):
            compare_views(b, altered)

    def test_match_volume_within_each_stratum(self):
        def row(g, n, s):
            return dict(group=g, delivered=True, harm=n, benefit=s, unclear=False)
        data = dict(base={0: row("clear", True, False), 1: row("clear", False, True),
                          2: row("null", True, False)},
                    sentence={0: row("clear", True, False)})
        result = matched_volume(data)
        self.assertEqual(result["n"], 1)
        self.assertEqual(result["expected"]["base"], dict(benefit=.5, harm=.5, unclear=0))
        self.assertEqual(result["expected"]["sentence"]["harm"], 1)
