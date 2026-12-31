"""Toy grids only. No model, stored labels or inference calls."""
import json
import random
import unittest

from nq_generation.design import CORE, OTHERS, cells
from nq_generation.paired import compute


def grid(groups=("clear", "clear", "lower", "null")):
    return [dict(stage=s, cell=c, group=g, k=str(i), benefit=False, harm=False)
            for i, g in enumerate(groups) for s in CORE + OTHERS for c in cells(s)]


class Paired(unittest.TestCase):
    def test_signs_denominators_and_exploratory_arms(self):
        rows = grid()
        for r in rows:
            core = r["stage"] in CORE and not r["cell"].startswith("schema")
            r["benefit"] = r["group"] != "null" and (
                not core or (r["stage"], r["cell"]) == ("reader3", "json-original"))
            r["harm"] = r["group"] == "null" and r["cell"] == "text-explicit"
        result = compute(rows, n=200)
        self.assertEqual(result["denominators"], dict(benefit=3, harm=4))
        self.assertEqual(result["strata"], dict(clear=2, lower=1, null=1))
        self.assertEqual(len(result["arms"]), 14)
        self.assertEqual(len(result["pairs"]), 16)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        for name, good, bad in [("format", .75, -.5), ("policy", -.75, .5), ("size", .75, 0)]:
            effect = result["primary"][name]
            self.assertEqual(effect["benefit"]["count"], good)
            self.assertEqual(effect["benefit"]["ci"], [good, good])
            self.assertAlmostEqual(effect["benefit"]["level"], 1 - .05 / 3)
            self.assertEqual(effect["harm"]["count"], bad)
            self.assertEqual(effect["harm"]["level"], .95)
        for pair in ("reader/schema-original - reader/json-original",
                     "reader3/json-original - reader3/text-original",
                     "reader3/json-original - reader/json-original"):
            self.assertEqual(result["pairs"][pair]["benefit"]["gains"], 3)
        for s in OTHERS:
            pair = result["pairs"][f"{s}/json-original - {s}/text-original"]
            self.assertEqual(pair["benefit"]["count"], 0)

    def test_only_primary_benefit_has_wider_tails(self):
        # Each endpoint is binomial(6, 1/2) on the six resampled clear cases.
        # The extremes have probability 1/64, between .025/3 and .025.
        rows = grid(("clear",) * 6 + ("lower", "null"))
        for r in rows:
            r["benefit"] = r["k"] in ("0", "1", "2") and r["cell"].startswith("json")
            r["harm"] = r["k"] in ("3", "4", "5") and r["cell"].startswith("json")
        result = compute(rows)
        self.assertEqual((result["n"], result["seed"]), (10000, 0))
        self.assertEqual(result["primary"]["format"]["benefit"]["ci"], [0, 6])
        self.assertEqual(result["primary"]["format"]["harm"]["ci"], [1, 5])
        self.assertEqual(result["arms"]["reader/json-original"]["benefit"]["ci"], [1, 5])

    def test_resample_together_and_hold_strata_fixed(self):
        rows = grid()
        for r in rows:
            r["benefit"] = r["k"] in ("0", "2")
            r["harm"] = r["group"] == "null"
        result = compute(rows, n=300)
        arm = result["arms"]["reader/text-original"]
        self.assertEqual(arm["benefit"]["ci"], [1, 3])
        self.assertFalse(arm["benefit"]["degenerate"])
        self.assertEqual(arm["harm"]["ci"], [1, 1])
        for contrast in [*result["pairs"].values(), *result["primary"].values()]:
            self.assertEqual(contrast["benefit"]["ci"], [0, 0])
            self.assertTrue(contrast["benefit"]["degenerate"])
        random.Random(19).shuffle(rows)
        self.assertEqual(compute(rows, n=300), result)

    def test_paired_gains_and_losses(self):
        rows = grid()
        for r in rows:
            text = r["cell"].startswith("text")
            r["benefit"] = r["k"] == ("0" if text else "1")
            r["harm"] = r["k"] == "3" and text
        result = compute(rows, n=400)
        pair = result["pairs"]["reader/json-original - reader/text-original"]
        self.assertEqual(pair["benefit"]["gains"], 1)
        self.assertEqual(pair["benefit"]["losses"], 1)
        self.assertEqual(pair["benefit"]["count"], 0)
        self.assertEqual(pair["benefit"]["ci"], [-2, 2])
        self.assertEqual(pair["harm"]["losses"], 1)
        self.assertEqual(pair["harm"]["count"], -1)
        self.assertEqual(result["primary"]["format"]["benefit"]["ci"], [-2, 2])

    def test_bad_panels(self):
        rows = grid()
        for bad in [rows[1:], rows + [rows[0]], grid(("clear", "lower")), []]:
            with self.assertRaises(ValueError):
                compute(bad, n=3)
        for change in (dict(group="null"), dict(group="unknown"), dict(kind="remove"),
                       dict(stage="diagnostic"), dict(cell="alone"), dict(benefit=1),
                       dict(harm=None), dict(benefit=True, harm=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compute([dict(rows[0], **change), *rows[1:]], n=3)
        with self.assertRaises(ValueError):
            compute(rows, n=0)
