"""Verify the frozen fourth split without downloading NQ or loading a reader."""
import unittest
from collections import Counter
from itertools import combinations
from unittest.mock import patch

from nq_200 import OUT as SECOND, QUOTAS, fingerprint, load, norm
from nq_200.build import REVISION, SHARDS, near
from nq_200.score import location
from nq_generation.design import controls, inputs
from nq_pilot import contains, digest, normalized, read
from nq_quote.cohort import GEN, OUT, SEED, previous, revision


class QuoteCohort(unittest.TestCase):
    def test_require_complete_prior_indexes(self):
        with self.assertRaisesRegex(ValueError, "previous corpus"):
            previous(SECOND / "passages.json", GEN / "passages.json")
        with patch("nq_quote.cohort.pilot_and_second", return_value=tuple(set() for _ in range(5))):
            with self.assertRaisesRegex(ValueError, "experiment 3 corpus"):
                previous(SECOND / "corpus.json", GEN / "passages.json")

    def test_frozen_inputs(self):
        meta = load(OUT / "index.json")
        self.assertEqual((meta["seed"], meta["revision"]), ("nq-quote-v1", REVISION))
        self.assertEqual((meta["shard_numbers"], meta["shards"]), ([5, 6], SHARDS[4:6]))
        self.assertEqual(meta["prior_corpus_sha256"], {
            path.name: load(path / "index.json")["corpus_sha256"] for path in (SECOND, GEN)})
        self.assertEqual(meta["pilot_sha256"], {
            name: fingerprint(read(name)) for name in ("inputs.json", "references.json")})
        for name in ("key", "queries", "ranking", "passages", "excluded"):
            field = "exclusions" if name == "excluded" else name
            self.assertEqual(fingerprint(load(OUT / f"{name}.json")), meta[field + "_sha256"])
        refs, excluded = load(OUT / "key.json"), load(OUT / "excluded.json")
        self.assertEqual(Counter(r["group"] for r in refs.values()), QUOTAS)
        self.assertEqual(Counter(excluded.values()), meta["excluded"])
        self.assertEqual(len(refs) + len(excluded), meta["rows"])
        self.assertEqual(refs.keys(), load(OUT / "queries.json").keys())
        for k, r in refs.items():
            code = digest(SEED + "|" + r["id"])
            self.assertEqual(k, code[:16])
            self.assertNotIn(code, excluded)
            self.assertIsNotNone(revision(r["url"]))
            if r["group"] == "null":
                self.assertEqual((r["answer"], r["locations"], r["votes"]), (None, [], []))
                continue
            votes = Counter(i for a, i in r["votes"] if a == norm(r["answer"]))
            self.assertEqual(r["group"], "clear" if votes.total() >= 3 else "lower")
            self.assertTrue(r["locations"])
            omitted = meta["unindexable_locations"].get(k, [])
            self.assertEqual(sorted(r["locations"] + omitted),
                             sorted(i for i, n in votes.items() if i >= 0 and n >= 2))

    def test_disjoint_questions_and_sources(self):
        pilot = read("inputs.json").values()
        prior = [c["question"] for c in pilot]
        titles = {normalized(c["title"]) for c in pilot}
        texts = {normalized(t) for c in pilot for t in c["passages"].values()}
        sources = list(read("references.json").values())
        for path in (SECOND, GEN):
            q, _, docs = inputs(path)
            prior.extend(q.values())
            texts.update(normalized(p["body"]) for p in docs.values())
            sources.extend(load(path / "key.json").values())
            sources.extend(loc for p in docs.values() for loc in p["locators"])
        titles.update(normalized(s["title"]) for s in sources if "title" in s)
        q, _, docs = inputs(OUT)
        fresh = [set(normalized(s).split()) for s in q.values()]
        past = [set(normalized(s).split()) for s in prior]
        self.assertFalse(any(near(a, b) for a, b in combinations(fresh, 2)))
        self.assertFalse(any(near(a, b) for a in fresh for b in past))
        self.assertTrue(texts.isdisjoint(normalized(p["body"]) for p in docs.values()))
        current = list(load(OUT / "key.json").values())
        self.assertEqual(len({normalized(s["title"]) for s in current}), 200)
        current.extend(loc for p in docs.values() for loc in p["locators"])
        self.assertTrue(titles.isdisjoint(normalized(s["title"]) for s in current))
        self.assertTrue({s["id"] for s in sources}.isdisjoint(s["id"] for s in current))
        oldids = {revision(s["url"]) for s in sources}
        self.assertTrue(oldids.isdisjoint(revision(s["url"]) for s in current))

    def test_top_five_and_locator_integrity(self):
        q, ranks, docs = inputs(OUT)
        refs = load(OUT / "key.json")
        self.assertEqual(q.keys(), ranks.keys())
        self.assertEqual(docs.keys(), set().union(*ranks.values()))
        for k, ids in ranks.items():
            self.assertEqual(len(ids), 5)
            self.assertEqual(len(set(ids)), 5)
            if any(contains(docs[p]["body"], q[k]) for p in ids):
                self.assertEqual(refs[k]["group"], "null")
                self.assertTrue(contains(refs[k]["title"], q[k]))
        for pid, p in docs.items():
            self.assertEqual(pid, digest(p["body"])[:20])
            self.assertEqual(p["title"], p["locators"][0]["title"])
            for loc in p["locators"]:
                a, b = loc["tokens"]
                self.assertTrue(0 <= a < b and loc["candidate"] >= 0 and loc["section"] >= 0)
                self.assertIsNotNone(revision(loc["url"]))

    def test_removal_keeps_display_numbers(self):
        q, ranks, docs = inputs(OUT)
        refs = load(OUT / "key.json")
        panels = list(controls(q, ranks, docs, refs))
        self.assertEqual(Counter(kind for _, kind, _ in panels), dict(empty=20, intact=20, remove=20))
        for k, kind, panel in panels:
            full = list(enumerate(ranks[k], 1))
            kept = [(n, p) for n, p in full if not location(docs[p], refs[k])]
            self.assertEqual(panel, {"empty": [], "intact": full, "remove": kept}[kind])
            if kind == "remove":
                self.assertLess(len(panel), 5)
