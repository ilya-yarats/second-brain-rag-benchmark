"""Protocol invariants. Fixtures here test logic only and never enter the study."""
import unittest

from nq_final import ARMS, METHODS
from nq_final.audit import cards_for
from nq_final.paired import evaluate
from nq_final.retrieval import select
from nq_final.score import assess, counts, status, targets


class Study7(unittest.TestCase):
    def test_fixed_ties_exclude_baseline(self):
        scores = {m: dict(hits=1, first=0) for m in reversed(METHODS)}
        scores["bm25"]["hits"] = 4
        self.assertEqual(select(scores), "dense")
        scores["hybrid_ce"]["first"] = 1
        self.assertEqual(select(scores), "hybrid_ce")
        scores["dense_ce"]["hits"] = 2
        self.assertEqual(select(scores), "dense_ce")

    def test_filter_can_only_remove(self):
        for state in ("unknown", "malformed", "broken"):
            self.assertEqual(status(state, True, None), state)
        for v in ("N", "S", "U", "invalid"):
            self.assertEqual(status("answer", False, v), "delivered")
            self.assertEqual(status("answer", True, v) == "delivered", v == "S")
        with self.assertRaises(ValueError):
            status("answer", True, None)

    def test_support_is_neither_match_nor_locator(self):
        keys = {"q": dict(group="answer", answer="X", url="r", locations=[1])}
        doc = dict(title="T", body="Text", locators=[
            dict(title="T", url="u", candidate=1), dict(title="T", url="r", candidate=1)])
        proposal = dict(state="answer", uid="job", source=1, stop="stop",
                        pid="p", answer="x", judge="job2")
        parsed = {path+"/main/q": proposal for path in ("baseline", "alternative")}
        docs = {"p": doc}
        cards, links = cards_for(parsed, {"q": "Question?"}, docs)
        self.assertEqual(len(cards), 1)
        card = next(iter(cards))
        self.assertEqual(set(cards[card]), {"question", "answer", "evidence", "article"})
        search = dict(selected="dense", positions={"dense": {"q": 3}, "bm25": {"q": None}})
        votes = {card: dict(label="U", a="S", b="N")}
        def score():
            rows = assess(parsed, keys, docs, links, votes, {"job2": {"raw": "N"}}, search)
            return {r["arm"]: r for r in rows}
        panel = score()
        base = panel["baseline"]
        self.assertTrue(base["exact"] and base["unclear"] and base["harm_or_unclear"])
        self.assertFalse(base["accepted"] or base["benefit"] or base["harm"] or base["hit"])
        self.assertTrue(panel["search"]["hit"])
        self.assertFalse(panel["combined"]["delivered"] or panel["check"]["exact"])
        m = counts([base], votes)
        self.assertEqual(m["sensitivity"]["a"]["benefit"], 1)
        self.assertEqual(m["sensitivity"]["b"]["harm"], 1)
        votes[card].update(label="S", b="S")
        self.assertTrue(score()["baseline"]["benefit"])
        self.assertFalse(score()["baseline"]["joint"])
        doc["locators"].reverse()
        self.assertTrue(score()["search"]["joint"])
        votes[card].update(label="N", a="N", b="N")
        self.assertTrue(score()["search"]["harm"])
        self.assertFalse(score()["search"]["benefit"])

    def test_thresholds_include_boundary_and_reject_zero_reference(self):
        base = dict(support={"N": 6}, benefit=10)
        combined = dict(support={"N": 3}, benefit=9, hit=340)
        self.assertTrue(all(targets(base, combined, [{"delivered": False}]).values()))
        failed = dict(support={"N": 4}, benefit=8, hit=339)
        self.assertFalse(any(targets(base, failed, [{"delivered": True}]).values()))
        zeros = dict(support={"N": 0}, benefit=0, hit=400)
        self.assertFalse(targets(zeros, zeros, [])["harm"])
        self.assertFalse(targets(zeros, zeros, [])["retained"])

    def test_paired_bootstrap_and_validation(self):
        def row(k, arm, group, score):
            return dict(k=k, kind="main", arm=arm, group=group,
                        delivered=bool(score), joint=False, benefit=score=="E",
                        harm=score=="N", unclear=score=="U", harm_or_unclear=score in ("U","N"))
        cells = {"q": ("N", "E", "", "E"), "r": ("U", "N", "U", "")}
        rows = [row(k, a, "answer" if k == "q" else "null", f)
                for k, panel in cells.items() for a, f in zip(ARMS, panel)]
        stats = evaluate(rows, n=40)
        self.assertEqual(evaluate(list(reversed(rows)), n=40), stats)
        main = stats["pairs"]["combined-baseline"]
        self.assertEqual(main["benefit"]["ci"], [1, 1])
        self.assertEqual(main["harm"]["lost"], 1)
        self.assertEqual(main["harm_or_unclear"]["count"], -2)
        self.assertEqual(stats["matched"]["volumes"], dict(answer=0, null=0))
        for broken in (rows[1:], rows+rows[0:1], [*rows[:-1], dict(rows[-1], delivered=True)]):
            with self.assertRaises(ValueError):
                evaluate(broken, n=40)
