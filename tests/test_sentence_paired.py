"""Synthetic paired panels only. No model runs or stored outcomes."""
import json
import random
import unittest

from nq_sentence.paired import compute


def panel(groups=("clear", "clear", "lower", "null")):
    return [dict(k=str(i), group=g, model=model, arm=arm, kind="main",
                 delivered=False, harm=False, benefit=False, unclear=False)
            for i, g in enumerate(groups) for model in ("3b", "7b")
            for arm in ("base", "sentence", "neighbors", "paragraph")]


class SentencePaired(unittest.TestCase):
    def test_inactive_questions_remain_paired(self):
        result = compute(panel(), n=20)
        self.assertEqual(json.loads(json.dumps(result, allow_nan=False)), result)
        self.assertEqual(result["strata"], dict(clear=2, lower=1, null=1))
        self.assertEqual(result["denominators"], dict(
            delivered=4, harm=4, benefit=3, unclear=4, harm_or_unclear=4))
        for model in result["models"].values():
            self.assertEqual(set(model["pairs"]), {
                "sentence-base", "neighbors-base", "paragraph-base",
                "neighbors-sentence", "neighbors-paragraph", "sentence-paragraph"})
            self.assertEqual(set(model["random"]), {"sentence", "neighbors", "paragraph"})
            for expected in model["random"].values():
                self.assertEqual(expected, dict(harm=0, benefit=0))
            for pair in model["pairs"].values():
                self.assertEqual(pair["unclear"], dict(
                    count=0, ci=[0, 0], level=.95, degenerate=True, gains=0, losses=0))

    def test_signed_discordances_for_non_nested_filters(self):
        rows = panel()
        for r in rows:
            if r["model"] == "7b":
                continue
            k = r["k"]
            if r["arm"] == "base" or r["arm"] == ("sentence" if k in ("0", "3") else "neighbors"):
                r.update(delivered=True, harm=k in ("0", "1"), benefit=k == "2", unclear=k == "3")
        result = compute(rows, n=400)
        model = result["models"]["3b"]
        pair = model["pairs"]["neighbors-sentence"]
        self.assertEqual(pair["harm"], dict(
            count=0, ci=[-2, 2], level=.9875, degenerate=False, gains=1, losses=1))
        self.assertEqual(pair["benefit"]["count"], 1)
        self.assertEqual(pair["unclear"]["count"], -1)
        self.assertEqual(pair["harm_or_unclear"]["losses"], 2)
        self.assertEqual(pair["harm_or_unclear"]["count"], -1)
        self.assertEqual(model["pairs"]["sentence-base"]["delivered"]["count"], -2)
        self.assertEqual(model["pairs"]["neighbors-paragraph"]["delivered"]["count"], 2)
        self.assertEqual(result["models"]["7b"]["arms"]["base"]["delivered"]["count"], 0)

    def test_strata_pairing_and_order_invariance(self):
        rows = panel()
        for r in rows:
            r.update(delivered=True, benefit=r["k"] in ("0", "2"), harm=r["group"] == "null")
        result = compute(rows, n=200, seed=7)
        for model in result["models"].values():
            self.assertEqual(model["arms"]["base"]["benefit"]["ci"], [1, 3])
            self.assertEqual(model["arms"]["base"]["harm"]["ci"], [1, 1])
            for pair in model["pairs"].values():
                self.assertEqual(pair["benefit"]["ci"], [0, 0])
        random.Random(9).shuffle(rows)
        self.assertEqual(compute(rows, n=200, seed=7), result)

    def test_four_comparisons_only_for_two_primary_endpoints_per_model(self):
        # Each extreme has probability 1/64, above .00625 but below .025.
        rows = panel(("clear",) * 6)
        for r in rows:
            if r["arm"] in ("base", "neighbors"):
                r.update(delivered=True, harm=int(r["k"]) < 3, benefit=int(r["k"]) >= 3)
        result = compute(rows)
        self.assertEqual((result["n"], result["seed"]), (10000, 0))
        self.assertEqual(result["denominators"]["benefit"], 6)
        for model in result["models"].values():
            for name, pair in model["pairs"].items():
                for metric, estimate in pair.items():
                    primary = name == "neighbors-sentence" and metric in ("benefit", "harm")
                    self.assertEqual(estimate["level"], .9875 if primary else .95)
            for metric in ("harm", "benefit"):
                self.assertEqual(model["pairs"]["neighbors-sentence"][metric]["ci"], [0, 6])
                self.assertEqual(model["pairs"]["neighbors-paragraph"][metric]["ci"], [1, 5])

    def test_random_thinning_conditions_on_each_stratums_base_deliveries(self):
        rows = panel(("clear",) * 4 + ("lower", "null"))
        kept = {"base": "01245", "sentence": "04", "neighbors": "014", "paragraph": "5"}
        for r in rows:
            k = r["k"]
            if k in kept[r["arm"]] and r["model"] == "3b":
                r.update(delivered=True, benefit=k in "04", harm=k in "125")
        models = compute(rows, n=20)["models"]
        self.assertEqual(models["3b"]["random"], {
            "sentence": dict(harm=2/3, benefit=4/3),
            "neighbors": dict(harm=4/3, benefit=5/3),
            "paragraph": dict(harm=1, benefit=0)})
        self.assertEqual(models["7b"]["random"]["sentence"], dict(harm=0, benefit=0))

    def test_reject_incomplete_panels_controls_and_invalid_outcomes(self):
        rows = panel()
        for bad in ([], rows[1:], rows + [rows[0]], [{}, *rows[1:]]):
            with self.assertRaises(ValueError):
                compute(bad, n=1)
        for change in (dict(k=" "), dict(group="other"), dict(group="lower"), dict(kind="remove"),
                       dict(model="other"), dict(arm="other"), dict(delivered=1), dict(harm=0),
                       dict(benefit=True), dict(delivered=True, harm=True, unclear=True),
                       dict(delivered=True, harm=True, benefit=True)):
            with self.subTest(change=change), self.assertRaises(ValueError):
                compute([dict(rows[0], **change), *rows[1:]], n=1)
        with self.assertRaises(ValueError):
            compute([dict(r, delivered=True, benefit=True) for r in panel(("null",))], n=1)
        for n, seed in ((0, 0), (True, 0), (1, .5)):
            with self.assertRaises(ValueError):
                compute(rows, n=n, seed=seed)

    def test_filters_must_inherit_delivered_base_outcomes(self):
        for arm in ("sentence", "neighbors", "paragraph"):
            for delivered in (True, False):
                rows = panel()
                for r in rows:
                    if r["arm"] == arm:
                        r.update(delivered=True, harm=True)
                    if r["arm"] == "base":
                        r.update(delivered=delivered)
                with self.subTest(arm=arm, delivered=delivered), self.assertRaises(ValueError):
                    compute(rows, n=1)
