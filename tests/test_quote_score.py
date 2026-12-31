import unittest
from copy import deepcopy
from unittest.mock import patch

from nq_200 import load
from nq_quote import OUT
from nq_quote.score import disposition, evaluate, source_check, tally


class Scoring(unittest.TestCase):
    def test_no_false_credit_for_withheld_outputs(self):
        for status in ("malformed", "unknown", "broken"):
            self.assertEqual(disposition(status, "verified", [0, 4], "S"), status)
        self.assertEqual(disposition("answer", "ask", None, None), "delivered")
        for arm in ("literal", "verified"):
            self.assertEqual(disposition("answer", arm, None, "S"), "not_verbatim")
        for verdict, expected in (("U", "ambiguous"), ("invalid", "invalid_verdict"),
                                  ("N", "unsupported"), ("S", "delivered")):
            for arm in ("verified", "check"):
                self.assertEqual(disposition("answer", arm, [0, 4], verdict), expected)
        self.assertEqual(disposition("answer", "literal", [0, 4], "N"), "delivered")

    def test_verifier_cannot_assign_its_own_support(self):
        k, name = "k", "main/ask/k"
        doc = dict(title="Site", locators=[dict(title="Site", candidate=4, url="u")])
        keys = {k: dict(group="clear", answer="A", locations=[4], url="u")}
        row = dict(status="answer", answer="A", pid="p", offsets=[0, 3], judge="x", uid="g")
        mapping = {name: dict(paragraph="full", excerpt="part")}

        def score(full, part, verdict):
            votes = {"full": {"label": full}, "part": {"label": part}}
            return evaluate("3b", {name: row}, mapping, {"x": {"raw": verdict}},
                            {"g": {"stop": "stop"}}, votes, {"p": doc}, keys)

        ask, literal, verified = score("N", "S", "S")
        self.assertTrue(verified["delivered"] and verified["harm"] and verified["exact"])
        self.assertTrue(verified["accepted"])
        self.assertFalse(verified["benefit"])
        self.assertEqual(tally([verified])["joint"], 0)
        ask, literal, verified = score("S", "N", "S")
        self.assertEqual(tally([verified])["benefit"], 1)
        self.assertEqual(tally([verified])["benefit_with_excerpt"], 0)
        ask, literal, verified = score("S", "S", "U")
        self.assertTrue(literal["benefit"])
        self.assertFalse(verified["benefit"] or verified["delivered"])
        self.assertIsNone(tally([verified])["precision"])
        self.assertEqual(tally([verified])["support"]["S"], 0)

    def test_snapshot_covers_unscored_ranges(self):
        docs = deepcopy(load(OUT / "passages.json"))
        first = next(iter(docs.values()))
        first["locators"][0]["tokens"][1] += 1
        with patch("nq_quote.score.load", side_effect=lambda f:
                   docs if f.name == "passages.json" else load(f)):
            with self.assertRaisesRegex(ValueError, "Changed frozen passages"):
                source_check()
