"""Check Series 3.1 sampling without raw shards, full indexes or model weights."""
import unittest
from collections import Counter
from itertools import combinations
from unittest.mock import patch

from nq_200 import fingerprint, load, norm
from nq_200.build import REVISION, near
from nq_generation.cohort import revision
from nq_inpage.cohort import (CORPUS_SEED, DEV, FINAL, FINAL_SEED, OUT, QUOTAS,
                              SECOND, SEED, SHARDS, THIRD, candidate, choose,
                              overlaps, previous)
from nq_pilot import digest, normalized, read


def page(n, title, question, group="answer"):
    return dict(id=str(n), page=title, question=question, group=group,
                url=f"https://en.wikipedia.org/w/index.php?oldid={n}")


def sample():
    words = ["Paris"] + ["word"] * 15
    doc = dict(title="A city", url="https://en.wikipedia.org//w/index.php?title=A_city&amp;oldid=3",
               tokens=dict(token=["<H2>", "Place", "<P>", *words, "</P>"],
                           is_html=[True, False, True] + [False] * 16 + [True]))
    candidates = dict(start_token=[2], end_token=[20], top_level=[True])
    ann = dict(long_answer=[dict(candidate_index=0, start_token=2, end_token=20)],
               short_answers=[dict(text=["Paris"], start_token=[3], end_token=[4])],
               yes_no_answer=[-1])
    return dict(id="5", question=dict(text="Which city?"), document=doc,
                long_answer_candidates=candidates, annotations=ann)


class Eligibility(unittest.TestCase):
    def test_historical_filters_before_annotation(self):
        row = sample()
        reason, item = candidate(row, set(), set(), set(), set())
        self.assertEqual(reason, "answer")
        self.assertEqual(item["locations"], [0])
        self.assertEqual(item["panel"][0], dict(body="Paris" + " word" * 15, section=1, tokens=[2, 20]))
        self.assertEqual(candidate(row, {"a city"}, set(), set(), set()), ("prior_source", None))
        self.assertEqual(candidate(row, set(), set(), set(), {"3"}), ("prior_source", None))
        self.assertEqual(candidate(row, set(), {"which city"}, set(), set()), ("prior_question", None))
        body = normalized(item["panel"][0]["body"])
        self.assertEqual(candidate(row, set(), set(), {body}, set()), ("empty", None))
        row["annotations"]["short_answers"][0]["text"] = ["Rome"]
        self.assertEqual(candidate(row, set(), set(), set(), set()), ("span_text", None))

    @patch("nq_inpage.cohort.QUOTAS", {"answer": 2, "null": 1})
    def test_caps_no_backfill_and_cross_group_disjointness(self):
        words = "a b c d e f g h i j k l m n o p q"
        records = {
            "g": page(7, "last", "a later question", "null"),
            "b": page(2, "city", "old question"),
            "a": page(1, "town", words + " r s t"),
            "c": page(3, "city", "new question", "null"),
            "d": page(2, "hill", "another question", "null"),
            "e": page(5, "lake", "question old", "null"),
            "f": page(6, "sea", "different query", "null"),
        }
        excluded = {}
        selected = choose(records, {words}, excluded)
        self.assertEqual(list(selected), ["b", "f"])
        self.assertEqual(excluded, dict(a="duplicate", c="same_page", d="same_page",
                                        e="duplicate", g="quota"))

    def test_overlap_in_hidden_locator(self):
        history = ({"hidden"}, {"which city"}, {"paris"}, {"2"}, {"2"})
        locs = [dict(page(i, title, ""), title=title) for i, title in [(1, "First"), (2, "Hidden")]]
        corpus = {"id": dict(body="Paris!", locators=locs)}
        self.assertEqual(overlaps(history, {"key": "City which?"}, corpus),
                         dict(titles=1, questions=1, ids=1, oldids=1, bodies=1))

    def test_partial_index_is_rejected(self):
        with patch("nq_inpage.cohort.through_quote", return_value=tuple(set() for _ in range(5))):
            with self.assertRaisesRegex(ValueError, "Wrong full v2 corpus"):
                previous(None, None, None, FINAL / "queries.json")


class FrozenCohort(unittest.TestCase):
    def test_shards_ledger_and_hashes(self):
        index = load(OUT / "index.json")
        self.assertEqual((index["revision"], index["split"]), (REVISION, "train"))
        self.assertEqual(index["shard_numbers"], list(range(len(SHARDS))))
        self.assertEqual(list(zip(index["shard_bytes"], index["shards"])), list(SHARDS))
        self.assertEqual(index["prior_corpus_sha256"], {
            p.name: load(p / "index.json")["corpus_sha256"] for p in (SECOND, THIRD, DEV, FINAL)})
        self.assertEqual(index["pilot_sha256"], {
            f: fingerprint(read(f)) for f in ("inputs.json", "references.json")})
        self.assertEqual((index["seed"], index["corpus_seed"]), (SEED, CORPUS_SEED))
        queries, refs, excluded = (load(OUT / f"{name}.json") for name in ("queries", "key", "excluded"))
        self.assertEqual(fingerprint(queries), index["queries_sha256"])
        self.assertEqual(fingerprint(refs), index["key_sha256"])
        self.assertEqual(fingerprint(excluded), index["exclusions_sha256"])
        ledger = load(FINAL / "excluded.json")
        self.assertEqual(fingerprint(ledger), index["v2_exclusions_sha256"])
        self.assertEqual(Counter(ledger.values())["quota"], index["v2_quota"])
        self.assertEqual(Counter(excluded.values()), index["excluded"])
        self.assertEqual(len(refs) + len(excluded), index["rows"])
        self.assertEqual(index["rows"] - index["excluded"]["not_v2_quota"], index["v2_quota"])
        self.assertEqual(index["eligible"], {"answer": 174, "null": 907})
        self.assertEqual(index["selected"], {"answer": 160, "null": 40})
        self.assertEqual(index["selected"], QUOTAS)
        self.assertEqual(Counter(r["group"] for r in refs.values()), index["selected"])
        self.assertEqual((index["articles"], index["paragraphs"], index["locators"]), (200, 4905, 4907))
        self.assertEqual(queries.keys(), refs.keys())
        self.assertEqual(sorted(revision(r["url"]) for r in refs.values()), index["article_oldids"])
        for key, r in refs.items():
            self.assertEqual(ledger[digest(FINAL_SEED + "|" + r["id"])], "quota")
            code = digest(SEED + "|" + r["id"])
            self.assertEqual(key, code[:16])
            self.assertNotIn(code, excluded)
            if r["group"] == "answer":
                self.assertTrue(norm(r["answer"]))
                self.assertEqual(len(r["locations"]), 1)
                self.assertEqual(r["votes"], [[norm(r["answer"]), r["locations"][0]]])
            else:
                self.assertEqual((r["answer"], r["locations"], r["votes"]), (None, [], []))

    def test_against_all_prior_queries_and_available_sources(self):
        index = load(OUT / "index.json")
        past = [r["question"] for r in read("inputs.json").values()]
        titles = {normalized(r["title"]) for r in read("inputs.json").values()}
        sources = list(read("references.json").values())
        for path in (SECOND, THIRD, DEV, FINAL):
            past.extend(load(path / "queries.json").values())
            sources.extend(load(path / "key.json").values())
            if path != FINAL:
                sources.extend(loc for p in load(path / "passages.json").values() for loc in p["locators"])
        titles.update(normalized(s["title"]) for s in sources if "title" in s)
        oldids = {revision(s["url"]) for s in sources} | set(load(FINAL / "index.json")["article_oldids"])
        current = list(load(OUT / "key.json").values())
        for values, prior in [({r["id"] for r in current}, {s["id"] for s in sources}),
                              ({normalized(r["title"]) for r in current}, titles),
                              ({revision(r["url"]) for r in current}, oldids)]:
            self.assertEqual(len(values), len(current))
            self.assertTrue(values.isdisjoint(prior))
        self.assertEqual(len(past), 1120)
        self.assertEqual(index["prior_counts"]["questions"], len(past))
        self.assertFalse(any(index["overlap"].values()))
        fresh = [set(normalized(q).split()) for q in load(OUT / "queries.json").values()]
        prior = [set(normalized(q).split()) for q in past]
        self.assertFalse(any(near(q, old) for q in fresh for old in prior))
        self.assertFalse(any(near(q, other) for q, other in combinations(fresh, 2)))
