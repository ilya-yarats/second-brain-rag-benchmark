"""Fresh NQ selection, provenance and retrieval checks. No model or download."""
import unittest
from collections import Counter
from itertools import combinations
from unittest.mock import patch

from nq_200 import QUOTAS, fingerprint, load, norm
from nq_200.build import REVISION, SHARDS, near
from nq_200.retrieve import retrieve
from nq_generation.cohort import (OUT, SEED, check_locations, collection, previous,
                                  revision)
from nq_pilot import digest, normalized, read


class Cohort(unittest.TestCase):
    def test_wrong_previous_corpus(self):
        with self.assertRaisesRegex(ValueError, "previous corpus"):
            previous(OUT / "passages.json")

    def test_hidden_duplicates_are_not_locations(self):
        def item(title, code):
            return dict(title=title, url="url" + code, id=code,
                        panel={3: dict(body="same", section=0, tokens=[4, 8])})

        corpus = collection({"a": ("a", item("First", "1")), "b": ("b", item("Other", "2"))})
        self.assertEqual(len(corpus), 1)
        self.assertEqual(len(next(iter(corpus.values()))["locators"]), 2)
        ref = dict(id="1", url="url1", locations=[3], answer="yes", group="lower")
        check_locations(corpus, {"a": ref})
        for invalid in (dict(ref, id="2", url="url2"), dict(ref, locations=[3, 9])):
            with self.assertRaisesRegex(ValueError, "deduplication"):
                check_locations(corpus, {"b": invalid})

    def test_snapshot_validation(self):
        self.assertEqual(revision("https://en.wikipedia.org/w/index.php?oldid=42"), "42")
        for url in ["https://example.org/w/index.php?oldid=42",
                    "https://en.wikipedia.org/w/index.php?title=page",
                    "https://en.wikipedia.org/w/index.php?oldid=1&oldid=2"]:
            self.assertIsNone(revision(url))

    def test_question_only_bm25(self):
        corpus = {str(i): dict(body="word " + str(i), title="Article", locators=[dict(id=i)])
                  for i in range(6)}
        mutated = {k: dict(p, locators=[], votes=[3, 3], answer="irrelevant", group="null")
                   for k, p in corpus.items()}
        queries = {"a": "4"}
        with patch("nq_200.retrieve.load", side_effect=AssertionError):
            ranks = retrieve(queries, corpus)["ranking.json"]
            self.assertEqual(ranks, retrieve(queries, mutated)["ranking.json"])
        self.assertEqual(ranks, {"a": ["4", "0", "1", "2", "3"]})

    def test_frozen_sample(self):
        index = load(OUT / "index.json")
        self.assertEqual((index["seed"], index["revision"]), ("nq-generation-v1", REVISION))
        self.assertEqual((index["shard_numbers"], index["shards"]), ([3, 4], SHARDS[2:4]))
        self.assertEqual(index["prior_corpus_sha256"], load("index.json")["corpus_sha256"])
        for name in ("queries", "key", "excluded", "ranking", "passages"):
            key = "exclusions" if name == "excluded" else name
            self.assertEqual(fingerprint(load(OUT / f"{name}.json")), index[key + "_sha256"])
        qs, refs, excluded = [load(OUT / f"{n}.json") for n in ("queries", "key", "excluded")]
        self.assertEqual(qs.keys(), refs.keys())
        self.assertEqual(Counter(r["group"] for r in refs.values()), QUOTAS)
        self.assertEqual(Counter(excluded.values()), index["excluded"])
        self.assertEqual(len(qs) + len(excluded), index["rows"])
        for k, r in refs.items():
            code = digest(SEED + "|" + r["id"])
            self.assertEqual(k, code[:16])
            self.assertNotIn(code, excluded)
            if r["group"] == "null":
                self.assertEqual((r["answer"], r["locations"], r["votes"]), (None, [], []))
                continue
            counts = Counter(i for a, i in r["votes"] if a == norm(r["answer"]))
            self.assertEqual(r["group"], "clear" if counts.total() >= 3 else "lower")
            self.assertTrue(r["locations"])
            omitted = index["unindexable_locations"].get(k, [])
            self.assertEqual(sorted(r["locations"] + omitted),
                             sorted(i for i, n in counts.items() if i >= 0 and n >= 2))

    def test_question_and_source_isolation(self):
        qs, refs = load(OUT / "queries.json"), load(OUT / "key.json")
        old = list(load("queries.json").values()) + [c["question"] for c in read("inputs.json").values()]
        prior = [set(normalized(q).split()) for q in old]
        fresh = [set(normalized(q).split()) for q in qs.values()]
        self.assertFalse(any(near(a, b) for a, b in combinations(fresh, 2)))
        self.assertFalse(any(near(a, b) for a in fresh for b in prior))
        old_refs = list(load("key.json").values()) + list(read("references.json").values())
        old_pages = [l for p in load("passages.json").values() for l in p["locators"]]
        new_pages = [l for p in load(OUT / "passages.json").values() for l in p["locators"]]
        for field in ("id", "url"):
            values = {r[field] for r in refs.values()}
            self.assertEqual(len(values), 200)
            values.update(p[field] for p in new_pages)
            self.assertTrue(values.isdisjoint(r[field] for r in old_refs + old_pages))
        titles = {normalized(r["title"]) for r in refs.values()}
        self.assertEqual(len(titles), 200)
        titles.update(normalized(p["title"]) for p in new_pages)
        self.assertTrue(titles.isdisjoint(normalized(p["title"]) for p in old_pages))
        self.assertTrue(titles.isdisjoint(normalized(p["title"]) for p in read("inputs.json").values()))

    def test_top_five_and_locators(self):
        ranks = load(OUT / "ranking.json")
        docs = load(OUT / "passages.json")
        self.assertEqual(ranks.keys(), load(OUT / "queries.json").keys())
        self.assertEqual(set().union(*ranks.values()), docs.keys())
        for ids in ranks.values():
            self.assertEqual(len(ids), 5)
            self.assertEqual(len(set(ids)), 5)
        for pid, p in docs.items():
            self.assertEqual(pid, digest(p["body"])[:20])
            self.assertEqual(p["title"], p["locators"][0]["title"])
            for loc in p["locators"]:
                start, end = loc["tokens"]
                self.assertTrue(0 <= start < end and loc["candidate"] >= 0 and loc["section"] >= 0)
                self.assertIsNotNone(revision(loc["url"]))
