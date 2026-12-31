"""Small controlled checks of retrieval behavior. No fixture enters a measured panel."""
import copy
import unittest

from nq_inpage.protocol import ARMS, catalog_entry, pages, rankings
from nq_inpage.score import classify, summarize
from nq_pilot import digest


def pid(i):
    return f"{i:020x}"


class WithinPage(unittest.TestCase):
    def setUp(self):
        # First five show page 1. An unshown runner-up belongs to page 2.
        self.catalog = {pid(i): [1 if i < 5 or i in (12, 21) else 2, i, 16] for i in range(23)}
        self.grouped = pages(self.catalog)
        self.record = dict(dense=[[pid(i), 1.-i*.01] for i in range(21)],
                           ce={pid(i): float(-i) for i in range(22)},
                           lexical=[pid(i) for i in (12, 0, 1, 2, 3, 4, 21)])
        self.record["ce"].update({pid(20): 3., pid(21): 4.})

    def ranks(self):
        return rankings(self.record, self.catalog, self.grouped)

    def test_matched_global_and_page_pools(self):
        arms, pool, k = self.ranks()
        self.assertEqual(k, 1)
        self.assertEqual(arms["page"], [pid(21), *map(pid, range(4))])
        self.assertEqual(arms["global"], [pid(20), *map(pid, range(4))])
        self.assertIn(pid(12), arms["fusion"])
        self.assertEqual(len(pool), 21)
        self.assertNotIn(pid(20), pool)
        self.assertNotIn(pid(22), pool)
        first = [p for p, _ in self.record["dense"][:20]]
        for target, stage in ((0, "hit"), (12, "ranked"), (21, "outside"), (20, "absent"), (7, "absent")):
            self.assertEqual(classify(pid(target), arms, self.catalog, first), stage)
        self.assertEqual(classify(None, arms, self.catalog, first), "null")

    def test_no_new_candidate_and_tie(self):
        self.record["ce"][pid(21)] = self.record["ce"][pid(4)]
        arms, _, _ = self.ranks()
        self.assertEqual(arms["page"], arms["baseline"])
        self.catalog[pid(21)][0] = 2
        self.grouped = pages(self.catalog)
        self.record["dense"].pop()
        self.record["lexical"].remove(pid(21))
        for i in [20, 21]:
            del self.record["ce"][pid(i)]
        arms, _, cost = self.ranks()
        self.assertEqual(cost, 0)
        self.assertEqual(arms["page"], arms["global"])

    def test_corruption_fails_closed(self):
        for mutate in (lambda r: r["ce"].pop(pid(21)), lambda r: r["dense"].pop(),
                       lambda r: r["lexical"].append(pid(20)),
                       lambda r: r["ce"].update({pid(20): float("nan")}),
                       lambda r: r["ce"].update({pid(22): 1000.}),
                       lambda r: r["dense"].reverse()):
            bad = copy.deepcopy(self.record)
            mutate(bad)
            with self.assertRaises((ValueError, KeyError)):
                rankings(bad, self.catalog, self.grouped)

    def test_only_first_revision_is_displayed(self):
        body = "word " * 17
        doc = dict(body=body, title="A",
                   locators=[dict(title=t, url=f"https://en.wikipedia.org/w/index.php?oldid={r}",
                                  candidate=r) for r, t in ((11, "A"), (22, "B"))])
        self.assertEqual(catalog_entry(digest(body)[:20], doc), [11, 11, 17])
        doc["locators"].reverse()
        with self.assertRaises(ValueError):
            catalog_entry(digest(body)[:20], doc)

    def test_nulls_have_no_hit_credit(self):
        arms, _, cost = self.ranks()
        cases = {"ref": dict(target=pid(21), arms=arms, stage="outside", extra=cost, expanded_rank=1),
                 "empty": dict(target=None, arms=arms, stage="null", extra=cost, expanded_rank=None)}
        s = summarize(cases, self.catalog)
        self.assertEqual((s["n"], s["total"]), (1, 2))
        self.assertEqual(set(s["arms"]), set(ARMS))
        self.assertEqual(s["arms"]["page"]["null_changed"], 1)
        self.assertEqual(s["comparisons"]["page"]["gains"], ["ref"])
        self.assertFalse(s["advance"])
