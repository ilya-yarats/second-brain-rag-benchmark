"""Cross-check the offline viewer and the public citation audit against frozen scores."""
import json
import unittest
from collections import Counter
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import audit
from benchmark import generation


class CitationAudit(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.payload = audit.build_payload()
        cls.cases = {c['id']: c for c in cls.payload['cases']}

    def test_payload_round_trip_and_scoring_parity(self):
        self.assertEqual(json.loads(json.dumps(self.payload)), self.payload)
        self.assertEqual(len(self.cases), 72)
        self.assertEqual(len(self.payload['notes']), 60)
        for case in self.cases.values():
            for method in audit.METHODS:
                with self.subTest(case=case['id'], method=method):
                    row = case[method]
                    metrics = generation(row['output'], row['context'], case)
                    self.assertEqual(len(row['context']), 5)
                    self.assertTrue(set(row['context']) <= self.payload['notes'].keys())
                    if case['gold']:
                        self.assertEqual(row['exact'], metrics['em'])
                        self.assertEqual(set(case['gold']) <= set(row['cited']), metrics['citation_complete'])
                        self.assertEqual(row['sourceMatch'], metrics['citations'])
                    else:
                        self.assertEqual(row['exact'] and row['sourceMatch'], metrics['abstain'])
                        self.assertIsNone(audit.mismatch(case, method))

    def test_bridge_retrieval_and_attribution_are_separate(self):
        bridges = [c for c in self.cases.values() if c['kind'] == 'bridge']
        self.assertEqual(len(bridges), 12)
        for m in audit.METHODS:
            missing = [c['id'] for c in bridges if not set(c['gold']) <= set(c[m]['context'])]
            self.assertEqual(missing, ['a23'])
            self.assertFalse(any(set(c['gold']) <= set(c[m]['cited']) for c in bridges))
        example = self.cases['b23']
        self.assertEqual(example['bm25']['cited'], ['B19'])
        self.assertEqual(example['graph_fusion']['cited'], ['B15'])
        self.assertEqual(audit.mismatch(example, 'bm25'), 'partial')
        self.assertEqual(audit.mismatch(example, 'graph_fusion'), 'wrong')

    def test_text_and_citation_overlap_excludes_abstentions(self):
        report = audit.render(self.payload)
        self.assertIn('| `bm25` | 14 | 12 | 8 | 26 |', report)
        self.assertIn('| `graph_fusion` | 16 | 10 | 6 | 28 |', report)

    def test_error_breakdown(self):
        for m, totals in [('bm25', {'none': 6, 'partial': 6}),
                          ('graph_fusion', {'none': 5, 'partial': 4, 'wrong': 1})]:
            errors = Counter(audit.mismatch(c, m) for c in self.cases.values())
            del errors[None]
            self.assertEqual(errors, totals)
            self.assertEqual(sum(c[m]['exact'] for c in self.cases.values() if c['gold']), 26)

    def test_repeated_invalid_and_extra_citations(self):
        case = {'answer': 'green', 'gold': ['A']}
        for raw, expected, error in [
            ('Green. [1] [1]', ['A'], None),
            ('green [0] [3]', ['INVALID'], 'wrong'),
            ('green [1] [2]', ['A', 'B'], 'wrong'),
            ('orange', [], None),
        ]:
            with self.subTest(raw=raw):
                row = audit.prediction(case, {'output': raw, 'context': ['A', 'B']})
                self.assertEqual(row['cited'], expected)
                self.assertEqual(audit.mismatch(case | {'bm25': row}, 'bm25'), error)

    def test_check_never_rewrites_stale_output(self):
        with TemporaryDirectory() as tmp, patch.object(audit, 'RESULTS', Path(tmp)), \
                patch.object(audit, 'build_payload', return_value=self.payload):
            target = Path(tmp) / 'audit.md'
            with self.assertRaises(SystemExit):
                audit.main(['--check'])
            self.assertFalse(target.exists())
            audit.main([])
            audit.main(['--check'])
            self.assertEqual(target.read_text(), audit.render(self.payload))
            target.write_text('stale')
            with self.assertRaises(SystemExit):
                audit.main(['--check'])
            self.assertEqual(target.read_text(), 'stale')
