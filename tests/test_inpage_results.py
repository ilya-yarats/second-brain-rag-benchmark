"""Regression checks on the sealed study, using only the standard library."""
from contextlib import redirect_stdout
from io import StringIO
import unittest

from nq_final.power import exact
from nq_inpage.diagnostics import diagnose, historical_sensitivity
from nq_inpage.protocol import ARMS, PANELS
from nq_inpage.score import assess, manifest


class RecordedStudy(unittest.TestCase):
    def test_reconstruct_all_methods_and_work(self):
        manifest(False)
        cases = {"fresh": (200, 160, [121, 121, 123, 120], 9204),
                 "old": (500, 400, [330, 329, 329, 326], 22325)}
        for split in PANELS:
            with self.subTest(split=split), redirect_stdout(StringIO()):
                m = assess(split)
                self.assertEqual((m["total"], m["n"], [m["arms"][a]["hits"] for a in ARMS],
                                  m["extras"]["total"]), cases[split])
                self.assertFalse(m["advance"])

    def test_reuse_historical_scores(self):
        pairs, changed, maximum = historical_sensitivity()
        self.assertEqual((pairs, changed), (2526, 363))
        self.assertLess(maximum, .000016)

    def test_new_targets_and_primary_test_limit(self):
        fresh = diagnose("fresh")
        self.assertEqual(fresh["initially_scored"], 151)
        self.assertEqual(fresh["misses"]["ranked", "6-10"], 19)
        self.assertEqual(fresh["misses"]["absent", "6-10"], 2)
        self.assertEqual(fresh["new_ranks"], [1, 6, 99])
        self.assertEqual(fresh["best_case_p"], .25)
        self.assertGreater(exact(5, 0), .05)
        self.assertLess(exact(6, 0), .05)
        old = diagnose("old")
        self.assertEqual(old["initially_scored"], 378)
        self.assertEqual(old["misses"]["ranked", "6-10"], 28)
        self.assertEqual(len(old["new_ranks"]), 17)
