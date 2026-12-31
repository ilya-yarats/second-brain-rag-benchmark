"""Check transfer artifacts from the released observations, using stdlib only."""
import unittest
from collections import Counter
from contextlib import redirect_stdout
from io import StringIO

from nq_200 import load
from nq_final import OUT, SEARCH
from nq_final.explorer import report
from nq_final.score import replay
from nq_final.tables import build


class TransferArchive(unittest.TestCase):
    def test_release_replay(self):
        with redirect_stdout(StringIO()):
            rows, data = replay()
            build()
        self.assertEqual(report().encode(), (OUT/"explorer.ru.html").read_bytes())
        self.assertEqual(data["selected"], "dense_ce")
        self.assertEqual(len(rows), 2100)
        self.assertEqual(data["evidence"]["n"], 453)
        self.assertEqual(data["raw_empty"], dict(bare_nulls=34, unknown=11, broken=5))
        self.assertEqual(data["arms"]["baseline"]["main"]["benefit"], 96)
        self.assertEqual(data["arms"]["baseline"]["main"]["support"]["N"], 27)
        self.assertFalse(data["passes"])
        self.assertFalse(data["goals"]["retrieved"])
        for split, target in (("dev", (112, 143)), ("final", (255, 330))):
            results = load(SEARCH/f"{split}-metrics.json")
            self.assertEqual(tuple(results["methods"][m]["hits"] for m in ("bm25", "dense_ce")), target)
        matched = Counter(r["k"] for r in rows if r["kind"] == "main")
        self.assertEqual(Counter(matched.values()), {4: 500})

    def test_checked_count_growth_is_on_different_questions(self):
        rows = load(OUT/"decisions.json")
        def successes(arm):
            return {r["k"] for r in rows if r["kind"] == "main" and
                    r["arm"] == arm and r["benefit"]}
        baseline, checked, combined = map(successes, ("baseline", "check", "combined"))
        withheld = baseline - checked
        self.assertEqual(len(withheld), 9)
        self.assertFalse(withheld & combined)
        self.assertEqual((len(combined - checked), len(checked - combined)), (30, 10))

    def test_exact_but_unsupported_is_retained(self):
        item = next(r for r in load(OUT/"decisions.json") if r["kind"] == "main"
                    and r["arm"] == "baseline" and r["k"] == "2fcc8b2ce8cf324b")
        self.assertTrue(item["exact"] and item["harm"])
        self.assertFalse(item["accepted"] or item["benefit"] or item["joint"])
        self.assertEqual(item["answer"], "Prince Edward Island")
