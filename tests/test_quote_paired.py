"""Small, fully synthetic question panels. No inference or stored observations."""
import json
import random
import unittest

from nq_quote.paired import compute


def grid(groups=("clear", "clear", "lower", "null")):
    return [dict(k=str(i), group=g, model=model, arm=arm,
                 delivered=False, harm=False, benefit=False, unclear=False)
            for i, g in enumerate(groups) for model in ("3b", "7b")
            for arm in ("base", "ask", "literal", "check", "verified")]


class QuotePaired(unittest.TestCase):
    def test_zero_coverage_keeps_every_question_and_arm(self):
        result = compute(grid(), n=100)
        self.assertEqual(result["denominators"], dict(
            delivered=4, harm=4, benefit=3, unclear=4, harm_or_unclear=4))
        self.assertEqual(result["strata"], dict(lower=1, clear=2, null=1))
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        for model in result["models"].values():
            self.assertEqual(len(model["arms"]), 5)
            self.assertEqual(set(model["pairs"]), {"ask-base", "literal-ask", "verified-literal",
                                                   "verified-base", "check-base", "verified-check"})
            self.assertEqual(set(model["random"]), {"check-base", "literal-ask", "verified-literal"})
            for estimate in model["random"].values():
                self.assertEqual(estimate, dict(harm=0, benefit=0))
            self.assertEqual(model["primary"],
                             dict(count=0, ci=[0, 0], level=.975, degenerate=True))

    def test_signed_changes_and_unclear_sensitivity(self):
        rows = grid()
        for r in rows:
            if r["model"] == "7b":
                continue
            after = r["arm"] in ("ask", "literal", "verified")
            r["delivered"] = True
            r["harm"] = r["k"] == ("1" if after else "0")
            r["benefit"] = r["k"] == ("0" if after else "1")
            r["unclear"] = r["k"] == "3" and not after
        result = compute(rows, n=400)
        model = result["models"]["3b"]
        pair = model["pairs"]["verified-base"]
        for metric in ("benefit", "harm"):
            self.assertEqual(pair[metric], dict(gains=1, losses=1, count=0,
                                                ci=[-2, 2], level=.95, degenerate=False))
        self.assertEqual(pair["harm_or_unclear"]["count"], -1)
        self.assertEqual(pair["harm_or_unclear"]["losses"], 2)
        self.assertEqual(pair["unclear"]["gains"], 0)
        self.assertEqual(result["models"]["7b"]["arms"]["ask"]["harm"]["count"], 0)

    def test_stratified_paired_draws_and_order_invariance(self):
        rows = grid()
        for r in rows:
            r["delivered"] = True
            r["benefit"] = r["k"] in ("0", "2")
            r["harm"] = r["group"] == "null"
        result = compute(rows, n=300, seed=3)
        for model in result["models"].values():
            self.assertEqual(model["arms"]["ask"]["benefit"]["ci"], [1, 3])
            self.assertEqual(model["arms"]["ask"]["harm"]["ci"], [1, 1])
            for pair in model["pairs"].values():
                self.assertEqual(pair["benefit"]["ci"], [0, 0])
                self.assertTrue(pair["benefit"]["degenerate"])
        random.Random(11).shuffle(rows)
        self.assertEqual(compute(rows, n=300, seed=3), result)

    def test_only_primary_harm_uses_two_comparison_adjustment(self):
        # Extreme draws each have probability 1/64, between .0125 and .025.
        rows = grid(("clear",) * 6 + ("lower", "null"))
        for r in rows:
            if r["arm"] in ("base", "check"):
                r["delivered"] = True
                r["harm"] = r["k"] in ("0", "1", "2")
                r["benefit"] = r["k"] in ("3", "4", "5")
        result = compute(rows)
        self.assertEqual((result["n"], result["seed"]), (10000, 0))
        for model in result["models"].values():
            self.assertEqual(model["primary"],
                             dict(count=-3, ci=[-6, 0], level=.975, degenerate=False))
            pair = model["pairs"]["verified-base"]
            self.assertEqual(pair["harm"]["ci"], [-5, -1])
            self.assertEqual(pair["benefit"]["ci"], [-5, -1])

    def test_random_subset_matches_per_group_delivery_counts(self):
        rows = grid(("clear",) * 4 + ("lower", "null"))
        for r in rows:
            # One inactive clear question. Keep two of three clear deliveries,
            # all of lower and none of null, then keep only one clear.
            if r["k"] == "3":
                continue
            if r["arm"] in ("literal", "check") and r["k"] not in ("0", "1", "4"):
                continue
            if r["arm"] == "verified" and r["k"] != "0":
                continue
            r["delivered"] = True
            r["benefit"] = r["k"] in ("0", "4")
            r["harm"] = r["k"] in ("1", "2", "5")
        model = compute(rows, n=100)["models"]["7b"]
        for key in ("literal-ask", "check-base"):
            self.assertAlmostEqual(model["random"][key]["harm"], 4/3)
            self.assertAlmostEqual(model["random"][key]["benefit"], 1 + 2/3)
            self.assertEqual(model["pairs"][key]["delivered"]["count"], -2)
        self.assertEqual(model["random"]["verified-literal"], dict(harm=.5, benefit=.5))

    def test_invalid_parameters_and_panels(self):
        rows = grid()
        for bad in ([], rows[1:], rows + [rows[0]], grid(("clear", "lower")),
                    [{}, *rows[1:]]):
            with self.assertRaises(ValueError):
                compute(bad, n=3)
        for change in (dict(k=None), dict(group="null"), dict(group="invalid"), dict(kind="remove"),
                       dict(model="other"), dict(arm="other"), dict(harm=1), dict(delivered=0),
                       dict(benefit=True), dict(delivered=True, benefit=True, unclear=True),
                       dict(delivered=True, harm=True, unclear=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compute([dict(rows[0], **change), *rows[1:]], n=3)
        for n, seed in ((True, 0), (0, 0), (1, .5)):
            with self.assertRaises(ValueError):
                compute(rows, n=n, seed=seed)

    def test_filters_cannot_add_deliveries_or_change_retained_outcomes(self):
        for later, earlier in (("check", "base"), ("literal", "ask"), ("verified", "literal")):
            for alter in (True, False):
                rows = grid()
                for r in rows:
                    if r["arm"] == later:
                        r.update(delivered=True, harm=True)
                    if alter and r["arm"] in (earlier, "ask"):
                        r["delivered"] = True
                with self.subTest(later=later, alter=alter), self.assertRaises(ValueError):
                    compute(rows, n=3)
