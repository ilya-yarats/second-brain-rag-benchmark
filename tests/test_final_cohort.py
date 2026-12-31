"""Offline fixture and split checks without a reader or the raw NQ shards."""
import unittest
from collections import Counter
from itertools import combinations
from unittest.mock import patch

from nq_200 import fingerprint, load, norm
from nq_200.build import REVISION, near
from nq_final.cohort import (ARTICLES, CORPUS_SEED, DEV, OUT, QUOTAS, SECOND, SEED,
                             SHARDS, THIRD, articles, choose, classify, previous, revision)
from nq_pilot import digest, normalized, read


def sample(candidate=2, spans=("Paris",)):
    bounds = (-1, -1) if candidate == -1 else (0, 3)
    loc = dict(candidate_index=candidate, start_token=bounds[0], end_token=bounds[1])
    short = dict(text=list(spans), start_token=[1]*len(spans), end_token=[2]*len(spans))
    ann = dict(long_answer=[loc], short_answers=[short], yes_no_answer=[-1])
    return dict(document=dict(tokens=dict(token=["<P>", "Paris", "</P>"],
                                          is_html=[True, False, True])), annotations=ann)


def page(i, title, question, group="answer"):
    return dict(id=str(i), page=title, question=question, group=group,
                url=f"https://en.wikipedia.org/w/index.php?oldid={i}")


class Eligibility(unittest.TestCase):
    def test_single_span_and_source_boundaries(self):
        panel = {2: dict(tokens=[0, 3])}
        row = sample()
        self.assertEqual(classify(row, panel),
                         ("answer", dict(answer="Paris", locations=[2], votes=[["paris", 2]])))
        self.assertEqual(classify(row, {}), ("no_paragraph", None))
        self.assertEqual(classify(sample(spans=("Paris", "Paris")), panel), ("multi_span", None))
        self.assertEqual(classify(sample(spans=("Rome",)), panel), ("span_text", None))
        row["annotations"]["short_answers"][0]["end_token"] = [4]
        with self.assertRaisesRegex(ValueError, "coordinates"):
            classify(row, panel)

    def test_null_is_distinct_from_long_only_and_yes_no(self):
        self.assertEqual(classify(sample(spans=()), {}), ("long_only", None))
        row = sample(-1, ())
        self.assertEqual(classify(row, {}), ("null", dict(answer=None, locations=[], votes=[])))
        row["annotations"]["yes_no_answer"] = [1]
        self.assertEqual(classify(row, {}), ("annotation_type", None))
        row["annotations"]["yes_no_answer"] = [-1, -1]
        self.assertEqual(classify(row, {}), ("annotation_type", None))
        row = sample(-1, ())
        row["annotations"]["long_answer"][0]["start_token"] = 0
        with self.assertRaisesRegex(ValueError, "Inconsistent null"):
            classify(row, {})

    @patch("nq_final.cohort.QUOTAS", {"answer": 1, "null": 1})
    def test_near_duplicates_across_groups_and_old_pages(self):
        records = {
            "a": page(1, "a", "a b c d e f g"),
            "b": page(2, "b", "the first question"),
            "c": page(3, "c", "question the first", "null"),
            "d": page(4, "b", "another question", "null"),
            "e": page(2, "e", "a second question", "null"),
            "f": page(5, "f", "an unrelated question", "null"),
        }
        excluded = {}
        selected = choose(records, {"a b c d e f"}, excluded)
        self.assertEqual(set(selected), {"b", "f"})
        self.assertEqual(excluded, dict(a="duplicate", c="duplicate", d="same_page", e="same_page"))
        with self.assertRaisesRegex(ValueError, "Quota null"):
            choose({"b": records["b"]}, set(), {})

    @patch("nq_final.cohort.ARTICLES", 2)
    def test_independent_fill_keeps_exact_selected_revision(self):
        primary = page(1, "same", "q")
        extras = [page(9, "same", "q"), page(2, "two", "q"), page(3, "three", "q")]
        a = articles({"key": primary}, extras)
        self.assertEqual(a, articles({"key": primary}, reversed(extras)))
        self.assertEqual(a["same"][1], primary)
        winner = min(extras[1:], key=lambda r: digest(CORPUS_SEED + "|" + r["id"]))
        self.assertEqual(a[winner["page"]][1], winner)
        with self.assertRaisesRegex(ValueError, "Insufficient"):
            articles({"key": primary}, extras[:1])

    def test_no_partial_prior_indexes(self):
        with self.assertRaisesRegex(ValueError, "previous corpus"):
            previous(SECOND / "passages.json", THIRD / "passages.json", DEV / "passages.json")
        with patch("nq_final.cohort.through_third", return_value=tuple(set() for _ in range(5))):
            with self.assertRaisesRegex(ValueError, "experiment 4 corpus"):
                previous(SECOND / "passages.json", THIRD / "passages.json", DEV / "passages.json")


class FrozenCohort(unittest.TestCase):
    def test_records_and_provenance(self):
        meta = load(OUT / "index.json")
        refs, queries, excluded = [load(OUT / name) for name in ("key.json", "queries.json", "excluded.json")]
        self.assertEqual((meta["split"], meta["revision"]), ("train", REVISION))
        self.assertEqual((meta["seed"], meta["corpus_seed"]), ("nq-final-v1", "nq-final-corpus-v1"))
        self.assertEqual(meta["shard_numbers"], list(range(len(SHARDS))))
        self.assertEqual(list(zip(meta["shard_bytes"], meta["shards"])), list(SHARDS))
        self.assertEqual(meta["prior_corpus_sha256"], {
            p.name: load(p / "index.json")["corpus_sha256"] for p in (SECOND, THIRD, DEV)})
        self.assertEqual(meta["pilot_sha256"], {
            n: fingerprint(read(n)) for n in ("inputs.json", "references.json")})
        self.assertEqual(fingerprint(refs), meta["key_sha256"])
        self.assertEqual(fingerprint(queries), meta["queries_sha256"])
        self.assertEqual(fingerprint(excluded), meta["exclusions_sha256"])
        self.assertEqual(refs.keys(), queries.keys())
        self.assertEqual(Counter(excluded.values()), meta["excluded"])
        self.assertEqual(len(refs) + len(excluded), meta["rows"])
        self.assertEqual(QUOTAS, {"answer": 400, "null": 100})
        self.assertEqual(Counter(r["group"] for r in refs.values()), QUOTAS)
        self.assertEqual(meta["articles"], ARTICLES)
        self.assertEqual(len(set(meta["article_oldids"])), 1868)
        self.assertEqual(len({normalized(r["title"]) for r in refs.values()}), 500)
        self.assertEqual(len({revision(r["url"]) for r in refs.values()}), 500)
        for k, r in refs.items():
            code = digest(SEED + "|" + r["id"])
            self.assertEqual(k, code[:16])
            self.assertNotIn(code, excluded)
            self.assertIn(revision(r["url"]), meta["article_oldids"])
            if r["group"] == "null":
                self.assertEqual((r["answer"], r["locations"], r["votes"]), (None, [], []))
            else:
                self.assertTrue(norm(r["answer"]))
                self.assertEqual(len(r["locations"]), 1)
                self.assertEqual(r["votes"], [[norm(r["answer"]), r["locations"][0]]])

    def test_disjoint_questions_and_historical_sources(self):
        prior = [c["question"] for c in read("inputs.json").values()]
        titles = {normalized(c["title"]) for c in read("inputs.json").values()}
        sources = list(read("references.json").values())
        for path in (SECOND, THIRD, DEV):
            prior.extend(load(path / "queries.json").values())
            sources.extend(load(path / "key.json").values())
            sources.extend(loc for p in load(path / "passages.json").values() for loc in p["locators"])
        titles.update(normalized(s["title"]) for s in sources if "title" in s)
        current = list(load(OUT / "key.json").values())
        self.assertTrue(titles.isdisjoint(normalized(r["title"]) for r in current))
        self.assertTrue({s["id"] for s in sources}.isdisjoint(r["id"] for r in current))
        self.assertTrue({revision(s["url"]) for s in sources}.isdisjoint(
            load(OUT / "index.json")["article_oldids"]))
        fresh = [set(normalized(q).split()) for q in load(OUT / "queries.json").values()]
        past = [set(normalized(q).split()) for q in prior]
        self.assertFalse(any(near(a, b) for a, b in combinations(fresh, 2)))
        self.assertFalse(any(near(a, b) for a in fresh for b in past))
