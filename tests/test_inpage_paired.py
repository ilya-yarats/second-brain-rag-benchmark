"""Small paired retrieval controls, independent of the saved rankings."""
import unittest

from nq_inpage.paired import compare


class InPagePaired(unittest.TestCase):
    def test_sorted_pairs_and_rate_denominators(self):
        baseline = dict(h=None, g=4, f=None, e=1, d=2, c=None, b=None, a=None)
        method = dict(a=1, b=5, c=1, d=None, e=2, f=None, g=4, h=None)
        result = compare(baseline, method)
        self.assertEqual(result, dict(
            n=8, before=3, after=5, gains=["a", "b", "c"], losses=["d"],
            delta=2, ci=[-2, 6], p=.625, top1_delta=1/8, mrr5_delta=.15))
        self.assertEqual(result, compare(dict(sorted(baseline.items())), method))

    def test_all_gains_and_all_losses(self):
        hits = {str(i): 1 for i in range(6)}
        misses = dict.fromkeys(hits)
        for before, after, sign in [(misses, hits, 1), (hits, misses, -1)]:
            result = compare(before, after)
            self.assertEqual(result["delta"], 6 * sign)
            self.assertEqual(result["ci"], [6 * sign] * 2)
            self.assertEqual(result["p"], 2/64)
            self.assertEqual(result["top1_delta"], sign)
            self.assertEqual(result["mrr5_delta"], sign)

    def test_hit_ties_preserve_rank_changes(self):
        self.assertEqual(compare(dict(a=1, b=None), dict(a=2, b=None)), dict(
            n=2, before=1, after=1, gains=[], losses=[], delta=0,
            ci=[0, 0], p=1., top1_delta=-.5, mrr5_delta=-.25))

    def test_invalid_inputs(self):
        for bad in [None, {}, {"b": 1}, dict(a=1, b=None)]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare(dict(a=1), bad)
        for bad in [{}, {" ": None}, {None: 1}]:
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                compare(bad, bad)
        for rank in (True, False, -1, 0, 6, 1., "2"):
            with self.subTest(rank=rank), self.assertRaises(ValueError):
                compare(dict(a=rank), dict(a=None))
            with self.subTest(rank=rank), self.assertRaises(ValueError):
                compare(dict(a=None), dict(a=rank))
