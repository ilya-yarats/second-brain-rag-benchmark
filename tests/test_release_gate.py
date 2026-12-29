import copy
import io
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

import dataio
import passage_run
import release_gate as gate


class ReaderGate(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        _, cls.cases, cls.baseline = passage_run.frozen()
        cls.direct, cls.staged = gate.recorded_runs()

    def setUp(self):
        self.rows = copy.deepcopy(self.direct)
        self.hybrid = {r['case']: r for r in self.rows if r['method'] == 'graph_fusion'}

    def result(self):
        return gate.compare(self.cases, self.baseline, self.rows)['graph_fusion']

    def test_replay_has_no_regressions_despite_known_b23_failure(self):
        self.assertEqual(len(self.rows), 144)
        self.assertEqual(self.hybrid['b23']['output'], '90 minutes [3]')
        r = self.result()
        self.assertFalse(r['blocked'])
        self.assertEqual(r['metrics']['grounded']['new'], 16)
        self.assertEqual(r['metrics']['abstain']['n'], 12)

    def test_missing_citation_blocks_even_if_another_case_improves(self):
        self.hybrid['a07']['output'] = 'eastern pier'
        self.hybrid['b23']['output'] = '90 minutes [1] [2]'
        r = self.result()
        self.assertTrue(r['blocked'])
        self.assertEqual(r['metrics']['grounded'], dict(base=16, new=16, n=60,
                                                       lost=['a07'], gained=['b23']))
        self.assertEqual(r['metrics']['em']['lost'], [])
        self.assertEqual(r['losses']['a07'], ['All cited', 'Exact sources', 'Both'])

    def test_extra_source_fails_exact_set_only_and_abstention_is_separate(self):
        self.hybrid['a07']['output'] += ' [99]'
        self.hybrid['a06']['output'] = 'UNKNOWN [1]'
        r = self.result()
        self.assertEqual(r['losses']['a07'], ['Exact sources', 'Both'])
        self.assertEqual(r['losses']['a06'], ['Abstention'])

    def test_p95_is_per_method_and_inclusive(self):
        limit = self.result()['limit']
        for row in self.hybrid.values():
            row['ms'] = limit
        self.assertFalse(self.result()['blocked'])
        # Nearest rank 69 of 72: three slow samples fit, the fourth moves p95.
        for i, row in enumerate(list(self.hybrid.values())[:4]):
            row['ms'] += .001
            self.assertEqual(self.result()['blocked'], i == 3)

    def test_invalid_results_are_rejected(self):
        for edit in [dict(context=list(reversed(self.rows[0]['context']))),
                     dict(case='not-a-case'), dict(output='  '), dict(ms=True),
                     dict(ms=float('inf')), dict(ms=float('nan')), dict(ms=-1)]:
            with self.subTest(edit=edit), self.assertRaises(ValueError):
                gate.index([self.rows[0] | edit] + self.rows[1:], self.baseline)
        for rows in [self.rows[:-1], self.rows + self.rows[:1]]:
            with self.assertRaises(ValueError):
                gate.index(rows, self.baseline)

    def test_real_selector_regression_and_report(self):
        text, status = gate.evaluate()
        self.assertEqual(status, 0)
        self.assertIn('733.5735 ms', text)
        text, status = gate.evaluate(selector=True)
        self.assertEqual(status, 1)
        self.assertIn('| graph_fusion | Both | 16/60 | 7/60 | 13 | 4 |', text)
        self.assertIn('563.836 ms | 923.163 ms | 620.2196 ms', text)
        self.assertIn('graph_fusion: 14/60', text)
        self.assertEqual(text, (dataio.ROOT / 'results/selector-gate.md').read_text())

    def test_ci_uses_candidate_and_does_not_print_raw_outputs(self):
        with tempfile.TemporaryDirectory() as tmp, patch.object(gate, 'CANDIDATE', Path(tmp)):
            report = Path(tmp) / 'decision.md'
            args = ['--markdown', str(report)]
            path = Path(tmp) / 'answers.json'
            with redirect_stdout(io.StringIO()):
                self.assertEqual(gate.main(args), 2)
                path.write_text('{')
                self.assertEqual(gate.main(args), 2)
                dataio.dump(path, dict(dataset='wrong', results=self.rows))
                self.assertEqual(gate.main(args), 2)
                self.assertIn('INVALID', report.read_text())
                self.hybrid['a07']['output'] = 'untrusted | <img> [5]'
                dataio.dump(path, dict(dataset=dataio.dataset_id(), results=self.rows[::-1]))
                self.assertEqual(gate.main(args), 1)
                self.assertNotIn('untrusted', report.read_text())
                self.assertIn('| graph_fusion | a07 |', report.read_text())


if __name__ == '__main__':
    unittest.main()
