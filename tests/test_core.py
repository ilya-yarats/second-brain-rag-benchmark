"""Offline checks for the fixture, rankings, evidence metrics and reader contract."""
import math
import unittest
from collections import Counter

from benchmark import averages, generation, percentile, retrieval
from dataio import load, validate
from reader import parse, prompt
from search import expand, fuse, methods, ranked


class FixtureTests(unittest.TestCase):
    def test_labels_and_links(self):
        docs, cases = load()
        self.assertEqual(len(docs), 60)
        self.assertEqual(len(cases), 72)
        self.assertEqual(Counter(c['kind'] for c in cases), {
            'direct': 12, 'paraphrase': 24, 'bridge': 12,
            'conflict': 12, 'unanswerable': 12,
        })
        for note in docs.values():
            self.assertEqual(set(note), {'id', 'title', 'body', 'links'})
        for case in cases:
            with self.subTest(case=case['id']):
                gold = case['gold']
                if case['kind'] == 'unanswerable':
                    self.assertEqual((gold, case['answer']), ([], 'UNKNOWN'))
                    continue
                if case['kind'] == 'bridge':
                    self.assertIn(gold[1], docs[gold[0]]['links'])
                self.assertIn(case['answer'].casefold(), docs[gold[-1]]['body'].casefold())

    def test_invalid_links_and_leaked_labels(self):
        docs, cases = load()
        notes = list(docs.values())
        for edit in [{'links': ['absent']}, {'links': [notes[0]['id']]}, {'gold': []}]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                validate([notes[0] | edit, *notes[1:]], cases)
        for edit in [{'query': 'Where is A01?'}, {'gold': []}, {'answer': 'missing span'}]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                validate(notes, [cases[0] | edit])


class RankingTests(unittest.TestCase):
    def test_near_ties_match_frozen_query_order(self):
        # CPython 3.12+ sum(float) changes these ranks outside the top five.
        docs, cases = load()
        queries = {case['id']: case['query'] for case in cases}
        ranks = methods(docs)
        for method, case, start, expected in [
            ('logtf', 'c23', 8, ['C03', 'A09']),
            ('bm25', 'c14', 11, ['B08', 'A02']),
            ('bm25', 'c16', 15, ['B08', 'A01', 'A02']),
        ]:
            with self.subTest(method=method, case=case):
                order = ranks[method](queries[case])
                self.assertEqual(order[start:start+len(expected)], expected)

    def test_ties_and_rank_fusion(self):
        self.assertEqual(ranked({'b': 2, 'a': 2, 'c': 3}), ['c', 'a', 'b'])
        self.assertEqual(fuse(['b', 'a'], ['a', 'b']), ['a', 'b'])
        # A shared second place beats two isolated first places at k=60.
        self.assertEqual(fuse(['b', 'c'], ['a', 'c']), ['c', 'a', 'b'])
        self.assertEqual(fuse([], []), [])

    def test_one_hop_splits_mass_without_cascading(self):
        scores = {'a': 8, 'b': 4, 'c': 1, 'd': 0}
        links = {'a': ['b', 'c'], 'b': ['c'], 'c': ['d'], 'd': []}
        result = expand(scores, links, strength=0.5)
        self.assertEqual(result, {'a': 8, 'b': 6, 'c': 5, 'd': 0})
        self.assertEqual(scores['b'], 4)

    def test_rankers_receive_no_labels(self):
        docs, cases = load()
        for name, rank in methods(docs).items():
            with self.subTest(method=name):
                query = cases[0]['query']
                self.assertCountEqual(rank(query), docs.keys())
                self.assertEqual(rank(query), rank(query))


class MetricTests(unittest.TestCase):
    def test_bridge_partial_and_complete_evidence(self):
        partial = retrieval(['x', 'a'], ['a', 'b'])
        self.assertEqual((partial['hit1'], partial['hit5'], partial['complete5']), (0, 1, 0))
        self.assertEqual((partial['recall5'], partial['rr']), (0.5, 0.5))
        self.assertAlmostEqual(partial['ndcg5'], 1 / (math.log2(3) + 1))
        full = retrieval(['b', 'a'], ['a', 'b'])
        self.assertTrue(all(v == 1 for v in full.values()))

    def test_empty_ranking_and_unanswerable_denominator(self):
        miss = retrieval([], ['a'])
        self.assertEqual(len(miss), 6)
        self.assertTrue(all(v == 0 for v in miss.values()))
        self.assertEqual(retrieval(['x'], []), {})
        rows = [miss, retrieval(['a'], ['a']), retrieval([], [])]
        self.assertEqual(averages(rows)['hit1'], 0.5)

    def test_full_rank_and_nearest_rank_percentile(self):
        row = retrieval(list('abcdef'), ['f'])
        self.assertEqual((row['rr'], row['hit5'], row['ndcg5']), (1 / 6, 0, 0))
        self.assertEqual(percentile(list(range(21, 0, -1)), 0.95), 20)


class ReaderTests(unittest.TestCase):
    def test_prompt_uses_only_numbered_context_and_query(self):
        docs, cases = load()
        question = cases[0]['query']
        key = next(k for k in docs if k not in cases[0]['gold'])
        system, user = prompt(docs, [key], question)
        self.assertEqual(system['role'], 'system')
        self.assertIn('UNKNOWN', system['content'])
        expected = f"[1] {docs[key]['title']}\n{docs[key]['body']}\n\nQuestion: {question}"
        self.assertEqual(user, {'role': 'user', 'content': expected})

    def test_invalid_citations_and_bridge_grounding(self):
        context = ['b', 'a', 'c']
        case = {'answer': 'blue', 'gold': ['a', 'b']}
        self.assertEqual(parse('blue [0] [4]', context), ('blue', {'INVALID'}))
        self.assertEqual(generation('Blue. [2] [1]', context, case)['grounded'], 1)
        for output in ['blue [2]', 'blue [1] [2] [4]', 'blue [1] [2] [3]', 'red [1] [2]']:
            with self.subTest(output=output):
                self.assertEqual(generation(output, context, case)['grounded'], 0)

    def test_citation_completeness_is_independent_of_text_and_extra_sources(self):
        case = {'answer': 'blue', 'gold': ['a', 'b']}
        for output, em, complete, exact_set, joint in [
            ('blue [1] [1]', 1, 0, 0, 0),
            ('red [1] [2]', 0, 1, 1, 0),
            ('blue [1] [2] [3]', 1, 1, 0, 0),
            ('blue [1] [2] [4]', 1, 1, 0, 0),
            ('blue [1] [2] [1]', 1, 1, 1, 1),
            ('red', 0, 0, 0, 0),
        ]:
            with self.subTest(output=output):
                scores = generation(output, ['a', 'b', 'c'], case)
                self.assertEqual(scores, dict(em=em, citation_complete=complete,
                                              citations=exact_set, grounded=joint))

    def test_abstention_needs_an_explicit_uncited_unknown(self):
        case = {'gold': [], 'answer': 'UNKNOWN'}
        for output, expected in [('UNKNOWN', 1), ('', 0), ('UNKNOWN [1]', 0), ('blue', 0)]:
            self.assertEqual(generation(output, ['x'], case), {'abstain': expected})


if __name__ == '__main__':
    unittest.main()
