"""Public retrieval contract tests. No network or model runtime required."""
import unittest
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

from nq_200 import fingerprint, freeze
from nq_200.retrieve import shared_index
from nq_search import inputs
from nq_search.encode import passage
from nq_search.rank import lexical, store
from nq_search.replay import POOL, PROTOCOL, RERANK, STAGES, fusion, pool, rankings, replay
from search import fuse


def pid(i):
    return f"{i:020x}"


def example():
    row = {"bm25": [[pid(i), 100 - i] for i in range(POOL)],
           "dense": [[pid(i), (i - 30) / 100] for i in reversed(range(8, POOL + 8))]}
    row["hybrid"] = fusion(row)
    row["ce"] = [[p, 0.0] for p in sorted(pool(row))]
    return row


class SearchReplay(unittest.TestCase):
    def test_title_and_body_only(self):
        doc = dict(title="T", body="B", locators=[{"id": "secret"}])
        self.assertEqual(passage(doc), "T\nB")

    def test_historical_index_and_repeated_terms(self):
        docs = {pid(i): dict(title="São" if i % 4 else "NY", body="x " * (i + 1))
                for i in reversed(range(POOL + 5))}
        index = shared_index(docs)
        query = "SÃO x x"
        rows = lexical(index, query)
        self.assertEqual([p for p, _ in rows], index.bm25(query)[:POOL])
        self.assertEqual(rows, sorted(rows, key=lambda item: (-item[1], item[0])))
        self.assertEqual(lexical(index, "missing")[0], [pid(0), 0.0])

    def test_reciprocal_rank_and_reranker_eligibility(self):
        row = example()
        expected = fuse([p for p, _ in row["bm25"]], [p for p, _ in row["dense"]], k=60)
        self.assertEqual([p for p, _ in row["hybrid"]], expected[:RERANK])
        self.assertLess(len(row["ce"]), 3 * RERANK)
        output = rankings({"q": row})
        self.assertEqual(output["dense"]["q"], [pid(107-i) for i in range(5)])
        # Even a tie cannot introduce a candidate from another method's pool.
        self.assertEqual(output["dense_ce"]["q"], [pid(88+i) for i in range(5)])
        self.assertEqual(output["bm25_ce"]["q"], [pid(i) for i in range(5)])

    def test_reject_wrong_ce_identity_nonfinite_and_order(self):
        row = example()
        for field, position, pair in (("ce", -1, [pid(999), -1.0]),
                                      ("ce", 0, [pid(0), float("nan")]),
                                      ("hybrid", 0, [pid(0), 0.0]),
                                      ("dense", -1, row["dense"][0]),
                                      ("bm25", -1, [pid(99), 999])):
            with self.subTest(field=field, pair=pair):
                broken = deepcopy(row)
                broken[field][position] = pair
                with self.assertRaises(ValueError):
                    rankings({"q": broken})

    def test_hash_binding_without_answer_key(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            corpus, queries = {"p": {}}, {"q": "sample question"}
            freeze(root / "corpus.json", corpus, write=True)
            freeze(root / "queries.json", queries, write=True)
            freeze(root / "index.json", dict(corpus_sha256=fingerprint(corpus), paragraphs=1,
                                             queries_sha256=fingerprint(queries)), write=True)
            with patch.dict("nq_search.SOURCE", {"test": root}):
                self.assertEqual(inputs("test", root / "corpus.json")[:2], (corpus, queries))
                (root / "corpus.json").write_text("{}")
                with self.assertRaisesRegex(ValueError, "corpus drift"):
                    inputs("test", root / "corpus.json")

    def test_round_trip_and_drift_without_models(self):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            queries, row = {"q": "sample question"}, example()
            hashes = dict(corpus="a" * 64, queries=fingerprint(queries))
            freeze(root / "queries.json", queries, write=True)
            freeze(root / "index.json", dict(corpus_sha256=hashes["corpus"], paragraphs=120,
                                             queries_sha256=hashes["queries"]), write=True)
            report = dict(protocol=PROTOCOL, inputs=hashes, paragraphs=120, queries=1,
                          embeddings_sha256={"paragraphs": "a" * 64, "queries": "b" * 64},
                          truncated=dict(ce=0, queries=0, paragraphs=0), ce_pairs=len(row["ce"]),
                          ce_requests=3*RERANK, seconds=dict.fromkeys(STAGES, 0))
            with patch.dict("nq_search.SOURCE", {"test": root}), \
                    patch("nq_search.rank.OUT", root), patch("nq_search.replay.OUT", root), \
                    patch("builtins.print"):
                store("test", {"q": row}, report, write=True)
                self.assertEqual(replay("test"), rankings({"q": row}))
                (root / "test-candidates.json").write_text("{}")
                with self.assertRaisesRegex(ValueError, "observations drift"):
                    replay("test")
