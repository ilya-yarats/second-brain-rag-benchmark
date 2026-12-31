import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from nq_200 import load
from nq_quote import OUT, audit
from nq_quote.score import (disposition, empty_outputs, evaluate, prompt_changes,
                            source_check, spacing_span, tally)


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

    def test_spacing_is_diagnostic_only(self):
        self.assertEqual(spacing_span("March 15, 2018.", "On March 15 , 2018 ."), [3, 20])
        for query, source in [("1 2", "12"), ("east", "northeast"), ("abc", "ABC"),
                              ("45 days", "45 days or 45 days"), ("1,200", "1200"), (" ", " ")]:
            self.assertIsNone(spacing_span(query, source))

    def test_bare_nulls_are_not_valid_refusals(self):
        rows = {
            "empty/base/x": dict(uid="a", status="malformed"),
            "empty/ask/x": dict(uid="b", status="unknown"),
            "empty/ask/y": dict(uid="c", status="broken"),
        }
        raw = {"a": dict(raw="null\nnull"), "b": dict(raw='{"answer":null,"source":null,"quote":null}'),
               "c": dict(raw='{"answer":"A","source":1,"quote":"X"}')}
        self.assertEqual(empty_outputs(rows, raw), {
            "base": {"x": "bare_nulls"}, "ask": {"x": "valid_refusal", "y": "inspect"}})

    def test_pair_changes_distinguish_the_source(self):
        rows, generated = {}, {}
        for k, pair in enumerate([("A", "a"), ("A", "b"), ("A", None), (None, "a"), (None, None)]):
            for arm, value in zip(("base", "ask"), pair):
                key = f"main/{arm}/{k}"
                rows[key] = dict(uid=key, status="answer" if value else "malformed",
                                 pid=arm, answer=value)
                generated[key] = dict(raw=value or ("null null" if arm == "base" else "null null null"))
        self.assertEqual(prompt_changes(rows, generated), dict(
            pairs=dict(only_base=1, only_ask=1, same_answer=1, different_answer=1, neither=1),
            bare_nulls=dict(base=2, ask=2)))

    def test_incomplete_second_ledger_leaves_both_unwritten(self):
        with TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / "blind-0000.json").write_text('{"k": {}}')
            (root / "blind-0000_a.tsv").write_text("id\tlabel\treason\nk\tS\texplicit\n")
            (root / "blind-0000_b.tsv").write_text("id\tlabel\treason\n")
            with patch.multiple(audit, OUT=root, CACHE=root), patch.object(
                    audit, "inventory", return_value=({"k": {}}, {})):
                with self.assertRaisesRegex(ValueError, "Incomplete audit"):
                    audit.combine()
            self.assertFalse(list(root.glob("audit_*.tsv")))

    def test_snapshot_covers_unscored_ranges(self):
        docs = deepcopy(load(OUT / "passages.json"))
        first = next(iter(docs.values()))
        first["locators"][0]["tokens"][1] += 1
        with patch("nq_quote.score.load", side_effect=lambda f:
                   docs if f.name == "passages.json" else load(f)):
            with self.assertRaisesRegex(ValueError, "Changed frozen passages"):
                source_check()

    def test_archived_decisions_and_public_views(self):
        from nq_quote.score import replay
        from nq_quote.summary import summary
        from nq_quote.tables import NAMES, tables

        rows, metrics = replay()
        self.assertEqual(len(rows), 2600)
        self.assertEqual(sum(r["calls"] for r in metrics["runtime"].values()), 1407)
        self.assertEqual(metrics["runtime"]["gen7"]["timed_calls"], 514)
        self.assertEqual(metrics["agreement"]["matched"], 358)
        self.assertEqual((OUT / "TABLES.md").read_text(), tables(metrics))
        self.assertEqual((OUT / "report.ru.html").read_text(), summary(metrics))
        for model, expected in {
            "3b": [(136, 47, 31, 27), (74, 5, 19, 22), (150, 61, 36, 27),
                   (84, 33, 20, 14), (39, 3, 14, 11)],
            "7b": [(117, 9, 31, 40), (93, 4, 24, 34), (65, 3, 16, 25),
                   (17, 0, 2, 7), (15, 0, 2, 6)]
        }.items():
            model_data = metrics["models"][model]
            self.assertFalse(model_data["advance"])
            self.assertEqual(model_data["gates"], dict(harm_reduced=True, retains_benefit=False,
                                                       no_empty_deliveries=True))
            for arm, counts in zip(NAMES, expected, strict=True):
                group = [r for r in rows if r["model"] == model and r["arm"] == arm]
                self.assertFalse(any(r["delivered"] for r in group if r["kind"] == "empty"))
                self.assertEqual(tuple(sum(r[key] for r in group if r["kind"] == "main")
                                       for key in ("delivered", "harm", "unclear", "benefit")), counts)
