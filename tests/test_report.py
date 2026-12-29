import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from chart import chart
from dataio import ROOT
from report import integer_match, paired_interval, render, score
from search import fuse


class PublishedRun(unittest.TestCase):
    def test_reject_stale_fusion_before_writing_report(self):
        saved = ROOT / 'results'
        for method in ('fusion', 'graph_fusion'):
            with self.subTest(method=method), TemporaryDirectory() as tmp:
                out = Path(tmp)
                copyfile(saved / 'answers.json', out / 'answers.json')
                log = json.loads((saved / 'retrieval.json').read_text())
                # Preserve the whole reader context and the document permutation.
                ranking = log['rankings'][method]['a05']
                ranking[-2:] = ranking[-2:][::-1]
                (out / 'retrieval.json').write_text(json.dumps(log))
                with self.assertRaisesRegex(ValueError, f'Stale {method} a05'):
                    render(out)
                self.assertFalse((out / 'REPORT.md').exists())
                self.assertFalse((out / 'summary.json').exists())

    def test_integer_spelling_keeps_units_and_numeric_boundaries(self):
        for actual, expected in [('18 metres [1]', 'eighteen metres'), ('Thirty DAYS', '30 days'),
                                 ('0', 'zero'), ('90', 'ninety'), ('Blue folio.', 'blue folio')]:
            with self.subTest(actual=actual):
                self.assertTrue(integer_match(actual, expected))
        for actual in ('18', '18 feet', '18.0 metres', '1.8 metres', '1,8 metres', '018 metres',
                       '+18 metres', '-18 metres', '−18 metres', '1[2]8 metres', '18metres', '[1]'):
            with self.subTest(actual=actual):
                self.assertFalse(integer_match(actual, 'eighteen metres'))
        self.assertFalse(integer_match('18', '-18'))
        self.assertFalse(integer_match('1 8', '1.8'))
        self.assertFalse(integer_match('twenty-one', '21'))

    def test_replay(self):
        directory = ROOT / 'results'
        summary, cases, ranks, answers, _ = score(directory)
        self.assertEqual(summary, json.loads((directory / 'summary.json').read_text()))
        self.assertEqual(sum(map(len, answers.values())), 144)
        diagnostics = summary['diagnostics']
        for method, all2, all3 in [('bm25', 9, 11), ('fusion', 5, 10), ('graph_fusion', 3, 4)]:
            self.assertEqual(diagnostics['bridge'][method], dict(n=12, all2=all2, all3=all3, all5=11))
        for method, joint in [('bm25', 18), ('graph_fusion', 20)]:
            self.assertEqual(diagnostics['numerals'][method], {
                'n': 60, 'matches': 34, 'with_exact_citations': joint,
                'changed': ['a01', 'a04', 'b10', 'b13', 'c01', 'c04', 'c13', 'c19'],
            })
        for q in cases:
            with self.subTest(case=q):
                sources = [ranks[name][q] for name in ('bm25', 'dense', 'linked')]
                self.assertEqual(fuse(*sources[:2]), ranks['fusion'][q])
                self.assertEqual(fuse(*sources), ranks['graph_fusion'][q])

    def test_rebuild_reader_scorecard_and_chart(self):
        saved = ROOT / 'results'
        with TemporaryDirectory() as tmp:
            out = Path(tmp)
            for name in ('answers.json', 'retrieval.json'):
                copyfile(saved / name, out / name)
            with redirect_stdout(StringIO()):
                render(out)
            chart(json.loads((out / 'summary.json').read_text()), out / 'evidence.svg')
            for name in ('REPORT.md', 'evidence.svg'):
                self.assertEqual((out / name).read_bytes(), (saved / name).read_bytes())
            report = (out / 'REPORT.md').read_text()
            self.assertIn('| graph_fusion | 3/12 | 4/12 | 11/12 |', report)
            self.assertIn('| graph_fusion | 34/60 | 20/60 |', report)
            self.assertIn('| graph_fusion | 26/60 (43.3%) | 22/60 (36.7%) | 22/60 (36.7%) | 16/60 (26.7%) | 8/12', report)
            self.assertIn('| Juniper shed [1] | yes | no | no |', report)
            self.assertIn('| 18 metres [1] | no | yes | no |', report)
            self.assertIn('| UNKNOWN | — | — | yes |', report)

    def test_project_bootstrap(self):
        changes = {'a01': 1, 'a02': -1, 'b01': -1, 'b02': 1}
        self.assertEqual(paired_interval(changes), [0, 0, 0])
