"""Model-free tests of the frozen 200-question comparison."""
import unittest
from unittest.mock import patch

from nq_200 import QUOTAS, fingerprint, load, norm
from nq_200.build import classify, near
from nq_200.panels import blinded, neighbors
from nq_200.retrieve import shared_index
from nq_200.run import (check_results, generation_inputs, judge_input, parse, proposal,
                        verification_inputs)
from nq_200.score import (comparison, decision, f1, grade, ledger, paired, replay, snapshot,
                          tally, validate_sample)


class Protocol(unittest.TestCase):
    def test_normalized_scores(self):
        self.assertEqual(norm("MAY 31, 2012."), norm("May 31 , 2012"))
        for a, b in [("−10", "10"), ("2.1", "21"), ("5%", "5"), ("3 kg", "3 g")]:
            self.assertNotEqual(norm(a), norm(b))
        self.assertEqual(f1("", "missing"), 0)
        self.assertEqual(f1("a a b", "a b b"), 0.666667)

    def test_eligibility_votes(self):
        def sample(texts, ids):
            return dict(long_answer=[dict(candidate_index=k) for k in ids],
                        short_answers=[dict(text=[s] if s else []) for s in texts],
                        yes_no_answer=[-1]*5)
        p = {0: {}, 2: {}}
        ann = sample(["A", "a", "a", "B", ""], [0, 0, 2, 2, -1])
        self.assertEqual(classify(ann, p)[0], "clear")
        self.assertEqual(classify(ann, p)[1]["locations"], [0])
        self.assertIsNone(classify(ann, {2: {}})[1])
        ann["short_answers"][2]["text"] = ["another"]
        self.assertEqual(classify(ann, p)[0], "lower")
        ann["short_answers"][2]["text"] = ["B"]
        self.assertIsNone(classify(ann, p)[1])
        blank = sample([""]*5, [-1]*5)
        self.assertEqual(classify(blank, p)[0], "null")
        blank["yes_no_answer"][0] = 1
        self.assertIsNone(classify(blank, p)[1])
        self.assertTrue(near(set(range(17)), set(range(20))))
        self.assertFalse(near(set(range(16)), set(range(20))))

    def test_parsing(self):
        self.assertEqual(parse(" Paris [5]\n"), ("delivered", "Paris", 4))
        self.assertEqual(parse("UNKNOWN")[0], "abstained")
        for raw in ["", "UNKNOWN [1]", "now", "foo [3] [1]", "[5]", "x\nfoo [2]"]:
            self.assertEqual(parse(raw)[0], "malformed")
        for raw in ["x [0]", "x [6]", "x [02]"]:
            self.assertEqual(parse(raw)[0], "broken")
        self.assertEqual(decision("delivered", grade("S maybe")), "review")
        self.assertEqual(decision("delivered", "N"), "rejected")
        self.assertEqual(decision("abstained", "S"), "abstained")

    def test_hidden_labels(self):
        qs, docs, ranks = load("queries.json"), load("passages.json"), load("ranking.json")
        baseline = generation_inputs()
        altered = {k: dict(v, locators=[], votes=[-1], answer="leak", group="null")
                   for k, v in docs.items()}
        def locked(name):
            return {"queries.json": qs, "passages.json": altered, "ranking.json": ranks}[name]
        with patch("nq_200.run.load", side_effect=locked):
            self.assertEqual(generation_inputs(), baseline)
        k = next(iter(qs))
        self.assertEqual(shared_index(docs).bm25(qs[k]), shared_index(altered).bm25(qs[k]))
        pid = ranks[k][0]
        self.assertEqual(judge_input(qs[k], "x", docs[pid]),
                         judge_input(qs[k], "x", altered[pid]))
        self.assertNotIn("locators", str(proposal(qs[k], ranks[k], docs)))

    def test_control_selection(self):
        def doc(section, start, candidate):
            return dict(body="passage", title="article", locators=[
                dict(url="revision", title="article", section=section, candidate=candidate, tokens=[start, start+1])])
        docs = {"p": doc(1, 5, 1), "close": doc(1, 6, 2), "far": doc(3, 7, 3),
                "prev": doc(0, 0, 0), "after": doc(2, 10, 4)}
        alt = neighbors(docs, {"k": ("q", "answer", "p", docs["p"])})
        self.assertEqual(alt["k"]["pid"], "prev")
        self.assertEqual(neighbors({"p": docs["p"]}, {"k": ("q", "a", "p", docs["p"])}), {})

    def test_duplicate_text_cannot_credit_an_unseen_article(self):
        from nq_200.score import location
        first = dict(title="First", url="rev1", candidate=5)
        second = dict(title="Second", url="rev2", candidate=6)
        ref = dict(url="rev2", locations=[6])
        self.assertFalse(location(dict(title="First", locators=[first, second]), ref))
        self.assertTrue(location(dict(title="Second", locators=[second, first]), ref))
        with self.assertRaisesRegex(ValueError, "Displayed source"):
            location(dict(title="First", locators=[second, first]), ref)

    def test_excluded_and_locators(self):
        meta = load("index.json")
        excluded = load("excluded.json")
        self.assertEqual(fingerprint(excluded), meta["exclusions_sha256"])
        self.assertEqual(len(excluded)+sum(QUOTAS.values()), meta["rows"])
        qs, refs, ranks = load("queries.json"), load("key.json"), load("ranking.json")
        docs = load("passages.json")
        validate_sample(qs, refs, ranks, docs)
        next(iter(docs.values()))["locators"][0]["tokens"] = [-1, -1]
        with self.assertRaisesRegex(ValueError, "locator"):
            validate_sample(qs, refs, ranks, docs)
        refs[next(iter(qs))]["locations"] = [-1]
        with self.assertRaisesRegex(ValueError, "key"):
            validate_sample(qs, refs, ranks, docs)

    def test_zero_delivery_and_unknown_truth(self):
        row = dict(ordinary="abstained", checked="abstained", group="null")
        self.assertIsNone(tally([row], "ordinary")["precision"])
        self.assertIsNone(tally([row], "ordinary")["accuracy"])
        self.assertIsNone(comparison([row])["random_retained"]["N"])


class FrozenRun(unittest.TestCase):
    def test_prompt_or_observation_drift(self):
        batch, inputs = load("generation.json"), generation_inputs()
        check_results(batch, inputs, "reader")
        key = next(iter(inputs))
        batch["results"][key]["prompt_hash"] = "bad"
        with self.assertRaisesRegex(ValueError, "messages"):
            check_results(batch, inputs, "reader")
        del batch["results"][key]
        with self.assertRaisesRegex(ValueError, "observations"):
            check_results(batch, inputs, "reader")

    def test_complete_blinding(self):
        packet, mapping = blinded(verification_inputs())
        for x in packet.values():
            self.assertEqual(set(x), {"question", "proposed_answer", "article", "paragraph"})
        for f in ("audit_a.tsv", "audit_b.tsv"):
            self.assertEqual(len(ledger(f, packet.keys())), len(packet))
        self.assertEqual(len(mapping), len(load("verification.json")["results"]))

    def test_single_proposal_and_all_transitions(self):
        pairs, controls = paired()
        self.assertEqual(len(pairs), 200)
        eligible = sorted(k for k, r in pairs.items() if r["ordinary"] == "delivered")
        self.assertEqual({k for k in controls if k.endswith("/empty")},
                         {k + "/empty" for k in eligible[:20]})
        self.assertEqual(len(eligible), 4)
        self.assertEqual(len(controls), 8)
        self.assertEqual(sum(k.endswith("/adjacent") for k in controls), len(load("neighbors.json")))
        for row in pairs.values():
            if row["checked"] == "delivered":
                self.assertEqual(row["ordinary"], "delivered")
                self.assertEqual(row["evidence"]["verdict"], "S")
            if row["group"] == "null":
                self.assertIsNone(row["exact"])
        self.assertEqual(sum(r["accepted_location"] is True for r in pairs.values()), 2)

    def test_support_and_exact_location_can_diverge(self):
        from nq_pilot import read
        example = next(p for p in read("pairs.json") if p["passage"] == "b54f5e42")
        self.assertEqual((example["audit"], example["held"]), ("S", False))
        row = dict(ordinary="delivered", exact=True, f1=1, group="clear",
                   accepted_location=example["held"], evidence=dict(audit=example["audit"]))
        scores = tally([row], "ordinary")
        self.assertEqual((scores["correct_supported"], scores["joint"]), (1, 0))
        reverse = [r for r in load("pairs.json").values()
                   if r["accepted_location"] and r["evidence"]["audit"] == "N"]
        self.assertEqual(len(reverse), 1)

    def test_rebuild_scores(self):
        self.assertEqual(load("manifest.json"), snapshot())
        for name, data in replay().items():
            self.assertEqual(load(name), data)
        with patch("nq_200.score.snapshot", return_value={}):
            with self.assertRaisesRegex(ValueError, "manifest"):
                replay()


class Diagnostics(unittest.TestCase):
    def test_control_boundaries(self):
        from nq_200.format_check import failure
        self.assertEqual(failure("[1] 159"), ("prefix", (0, "159")))
        for text in ("[1] x [1]", "[6] x", "[1] x\nUNKNOWN", "missing", "[1] x\ny"):
            self.assertIsNone(failure(text)[1])

    def test_format_pass_is_separate(self):
        from nq_200.format_check import summarize
        analysis = summarize()
        self.assertEqual(analysis, load("format/review.json"))
        pairs = load("pairs.json")
        self.assertEqual(set(analysis["failures"]),
                         {k for k, r in pairs.items() if r["ordinary"] == "malformed"})
        self.assertEqual(len(analysis["prefix"]), 14)
        self.assertFalse(any(pairs[k]["evidence"] for k in analysis["prefix"]))

    def test_figures_and_stage_accounting(self):
        from nq_200.diagnostics import diagnostic
        from nq_200.figure import render
        from nq_200 import OUT
        data = diagnostic()
        self.assertEqual(data, load("diagnostics.json"))
        self.assertEqual(render(), (OUT / "delivery.svg").read_text(encoding="utf8"))
        self.assertEqual(sum(data["retrieval"]["reference"]["top5"].values()), 104)
        self.assertEqual(sum(data["retrieval"]["reference"]["missed"].values()), 56)
        m = load("metrics.json")
        self.assertEqual(sum(m["transitions"].values()), 200)
        self.assertEqual(m["intervals"]["net_1"]["count"], 1)
        self.assertFalse(m["further_filter_testing"])
