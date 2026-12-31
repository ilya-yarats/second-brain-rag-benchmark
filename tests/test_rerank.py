"""Fixed-pool, training separation and recorded-result tests for series 3.2."""
from contextlib import redirect_stdout
from io import StringIO
import unittest
from unittest.mock import patch

from nq_200 import load
from nq_rerank import ARMS, OUT
from nq_rerank.diagnostics import contrast
from nq_rerank.observe import sentences
from nq_rerank.rank import FEATURES, features, fit, orders, standardize
from nq_rerank.score import analyze, evaluate, exposure


class FixedCandidates(unittest.TestCase):
    def setUp(self):
        self.ids = [f"{i:020x}" for i in range(20)]
        self.docs = {p: dict(title="Race", body="The race took place in 1999 .",
                             locators=[dict(url=str(i))]) for i, p in enumerate(self.ids)}
        self.row = dict(dense=[[p, 2.-i] for i, p in enumerate(self.ids)],
                        ce={p: float(i) for i, p in enumerate(self.ids)})
        self.values = {p: [v] for p, v in self.row["ce"].items()}

    def raw(self):
        return features("When was the race?", self.row, self.values, self.docs)

    def test_ordering_and_ties(self):
        raw = self.raw()
        result = orders(raw, [0, 1, 0, 0, 0, 0, 0, 0])
        self.assertEqual(set(result), set(ARMS))
        for name in ("baseline", "sentence", "blend"):
            self.assertEqual(result[name], self.ids[::-1])
        for name in ("dense", "bm25", "learned"):
            self.assertEqual(result[name], self.ids)
        self.assertEqual(raw[self.ids[0]][-1], 1)
        self.assertTrue(all(v[-1] == 0 for v in standardize(raw).values()))
        self.assertEqual(orders(dict(reversed(list(raw.items()))), [0]*8)["learned"], self.ids)

    def test_no_reference_metadata_in_features(self):
        raw = self.raw()
        for doc in self.docs.values():
            doc["locators"] = []
            doc["answer"] = "other"
            doc["target"] = True
        self.assertEqual(self.raw(), raw)

    def test_invalid_pools_and_scores(self):
        p = self.ids[0]
        for invalid in ([], [0., 1.], [1.], [float("nan")]):
            self.values[p] = invalid
            with self.assertRaises(ValueError):
                self.raw()
        self.values.pop(p)
        with self.assertRaisesRegex(ValueError, "candidate"):
            self.raw()
        self.values[p] = [0.]
        self.row["dense"][-1][0] = p
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.raw()

    @patch("nq_rerank.observe.CHUNK", 2)
    @patch("nq_rerank.observe.encode")
    def test_spans_survive_batch_boundary(self, encode):
        observed = []

        def predict(batch, family):
            self.assertEqual(family, "ce")
            observed.extend(batch)
            return list(range(2+len(observed)-len(batch), 2+len(observed))), 0

        encode.side_effect = predict
        self.docs["b"] = dict(title="Run", body="First part . Next one . Last one .")
        runtime = {}
        with patch("nq_rerank.observe.perf_counter", side_effect=[1., 2.]):
            values = sentences({"q": "Question"}, {"q": {"ce": {self.ids[0]: 1., "b": 0.}}},
                               self.docs, runtime)
        self.assertEqual(values, {"q": {self.ids[0]: [1.], "b": [2., 3., 4.]}})
        self.assertEqual(runtime, dict(pairs=3, reused=1, sentence_s=1.))
        self.assertEqual(observed, [("Question", "Run\n" + s)
                                    for s in ("First part .", "Next one .", "Last one .")])

    def test_training_omits_unreachable_and_null(self):
        raw = self.raw()
        model = fit({"a": raw, "b": raw, "c": raw},
                    {"a": self.ids[0], "b": None, "c": "absent"})
        self.assertEqual(model["pairs"], 19)
        self.assertEqual(model["features"], list(FEATURES))
        self.assertEqual(model, fit({"a": raw}, {"a": self.ids[0]}))
        self.assertEqual(orders(raw, model["weights"])["learned"][0], self.ids[0])
        with self.assertRaisesRegex(ValueError, "No training pairs"):
            fit({"a": raw}, {"a": None})

    def test_substitution_rejected_even_outside_top_five(self):
        arms = {name: list(self.ids) for name in ARMS}
        arms["dense"][-1] = "outside"
        rows = {"q": dict(target=self.ids[0], arms=arms)}
        with self.assertRaisesRegex(ValueError, "substituted"):
            analyze(rows, self.docs, dict(n=1, reachable=1, total=1, hits=1))

    def test_negative_exposure_excludes_positives_and_unfitted_queries(self):
        arms = {name: list(self.ids) for name in ARMS}
        rows = {i: dict(target=p, arms=arms) for i, p in enumerate(self.ids[:2])}
        self.assertEqual(exposure({0: rows[0]}, rows, self.docs), {
            "neither": {"n": 1, "baseline": 1, "learned": 1},
            "same_passage": {"n": 1, "baseline": 1, "learned": 1}})
        self.assertEqual(exposure({"null": dict(arms=arms, target=None)}, rows, self.docs),
                         {"neither": {"n": 2, "baseline": 2, "learned": 2}})


class RecordedStudy(unittest.TestCase):
    def test_new_article_exposure_and_different_hits(self):
        result = contrast(load(OUT / "old-decisions.json"), load(OUT / "reserve-decisions.json"),
                          load(OUT / "passages.json"))
        pair = result["learned_vs_fusion"]
        self.assertEqual((len(pair["gains"]), len(pair["losses"]), pair["delta"]), (2, 2, 0))
        clean = result["by_exposure"]["neither"]
        self.assertEqual((clean["n"], clean["baseline"], clean["learned"], clean["fusion"]),
                         (81, 74, 74, 74))
        self.assertEqual(result["gains_on_visible_page"], dict(fusion=7, learned=7))

    def test_full_standard_library_replay(self):
        with redirect_stdout(StringIO()):
            decision = evaluate()
        self.assertEqual(decision, dict(primary_delta=4, replay_delta=10, p=.34375, advance=False))
        self.assertEqual(load(OUT / "model.json")["pairs"], 7182)
        for panel, expected in (("old", (330, 335, 346)), ("fresh", (121, 130, 131)),
                                ("reserve", (136, 140, 140))):
            m = load(OUT / f"{panel}-metrics.json")
            self.assertEqual(tuple(m["arms"][a]["hits"] for a in ("baseline", "fusion", "learned")),
                             expected)
