"""Offline checks of question isolation, reference coordinates and sample accounting."""
from collections import Counter
from itertools import combinations
from unittest import TestCase
from unittest.mock import patch

from nq_200 import fingerprint, load
from nq_200.build import near
from nq_generation.cohort import revision
from nq_pilot import digest, normalized
from nq_rerank.cohort import (FINAL, FINAL_SEED, INPAGE, OUT, SEED, History,
                              candidate, choose, history, visible)


def sample():
    words = ["Paris"] + ["word"] * 15
    tokens = dict(token=["<P>", *words, "</P>"], is_html=[True, *([False] * 16), True])
    doc = dict(title="City", url="https://en.wikipedia.org/w/index.php?oldid=10", tokens=tokens)
    ann = dict(long_answer=[dict(candidate_index=0, start_token=0, end_token=18)],
               short_answers=[dict(text=["Paris"], start_token=[1], end_token=[2])],
               yes_no_answer=[-1])
    row = dict(id="1", document=doc, question=dict(text="Which city?"), annotations=ann,
               long_answer_candidates=dict(start_token=[0], end_token=[18], top_level=[True]))
    loc = dict(id="1", title="City", url=doc["url"], tokens=[0, 18], candidate=0, section=0)
    return row, loc, " ".join(words)


class ReserveInputs(TestCase):
    def test_only_first_locator_and_exact_text(self):
        row, loc, body = sample()
        doc = dict(body=body, title="City", locators=[loc, dict(loc, id="2")])
        pages = visible({digest(body)[:20]: doc})
        self.assertEqual(set(pages), {"1"})
        prior = History(set(), set(), set(), set(), {})
        self.assertEqual(candidate(row, pages["1"], prior)[1]["answer"], "Paris")
        for change in (dict(tokens=[1, 18]), dict(id="2"), dict(url=loc["url"] + "1")):
            with self.assertRaisesRegex(ValueError, "Source mismatch"):
                candidate(row, {0: (dict(loc, **change), body)}, prior)
        with self.assertRaisesRegex(ValueError, "Source mismatch"):
            candidate(row, {0: (loc, body + "!")}, prior)
        row["annotations"]["short_answers"][0]["text"] = ["Rome"]
        self.assertEqual(candidate(row, pages["1"], prior), ("span_text", None))

    def test_no_reuse_of_target_articles(self):
        row, loc, body = sample()
        for change in (dict(ids={"1"}), dict(titles={"city"}), dict(revisions={"10"})):
            prior = History(set(), set(), set(), set(), {})._replace(**change)
            self.assertEqual(candidate(row, {0: (loc, body)}, prior), ("prior_source", None))

    @patch("nq_rerank.cohort.QUOTAS", {"answer": 2, "null": 1})
    def test_cross_group_near_matches_and_no_backfill(self):
        def item(title, number, question, group="null"):
            return dict(group=group, title=title, question=question,
                        url=f"https://en.wikipedia.org/w/index.php?oldid={number}")
        prior = "a b c d e f g h i j k l m n o p q"
        records = {
            "f": item("first", 1, "Name the country", "answer"),
            "a": item("city", 2, prior + " r s t", "answer"),
            "b": item("First!", 3, "new words"),
            "c": item("lake", 1, "what landmark"),
            "d": item("village", 4, "country the name"),
            "e": item("state", 5, "another question"),
            "g": item("sea", 6, "last record"),
        }
        excluded = {}
        self.assertEqual(list(choose(records, {prior}, excluded)), ["f", "e"])
        self.assertEqual(excluded, dict(a="duplicate", b="same_page", c="same_page",
                                        d="duplicate", g="quota"))


class FrozenReserve(TestCase):
    def test_history_and_source_bindings(self):
        prior = history()
        meta, queries, refs, excluded = (load(OUT / f"{n}.json") for n in
                                         ("index", "queries", "key", "excluded"))
        self.assertEqual(meta["prior_sha256"], prior.hashes)
        self.assertEqual(meta["corpus_sha256"], load(FINAL / "index.json")["corpus_sha256"])
        for field, obj in (("queries", queries), ("key", refs), ("exclusions", excluded)):
            self.assertEqual(meta[field + "_sha256"], fingerprint(obj))
        self.assertEqual(queries.keys(), refs.keys())
        self.assertEqual(len(refs) + len(excluded), 4284)
        self.assertEqual(Counter(excluded.values()), meta["excluded"])
        self.assertEqual(Counter(r["group"] for r in refs.values()), {"answer": 156, "null": 40})
        ledger = load(FINAL / "excluded.json")
        self.assertEqual(meta["v2_exclusions_sha256"], fingerprint(ledger))
        catalog = load(INPAGE / "old-catalog.json")
        visible_pages = {(str(r), i) for r, i, _ in catalog.values()}
        revisions = {r for r, _ in visible_pages}
        for k, r in refs.items():
            code = digest(SEED + "|" + r["id"])
            self.assertEqual(k, code[:16])
            self.assertNotIn(code, excluded)
            self.assertEqual(ledger[digest(FINAL_SEED + "|" + r["id"])], "quota")
            oldid = revision(r["url"])
            self.assertIn(oldid, revisions)
            self.assertEqual(len(r["locations"]), int(r["group"] == "answer"))
            for pos in r["locations"]:
                self.assertIn((oldid, pos), visible_pages)
        for old, new in ((prior.titles, {normalized(r["title"]) for r in refs.values()}),
                         (prior.ids, {r["id"] for r in refs.values()}),
                         (prior.revisions, {revision(r["url"]) for r in refs.values()})):
            self.assertEqual(len(new), len(refs))
            self.assertTrue(old.isdisjoint(new))
        old = [set(q.split()) for q in prior.questions]
        new = [set(normalized(q).split()) for q in queries.values()]
        self.assertFalse(any(near(a, b) for a in new for b in old))
        self.assertFalse(any(near(a, b) for a, b in combinations(new, 2)))
