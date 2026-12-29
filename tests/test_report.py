import json
import unittest
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory

from chart import chart
from dataio import ROOT
from report import paired_interval, render, score
from search import fuse


class PublishedRun(unittest.TestCase):
    def test_replay(self):
        directory = ROOT / 'results'
        summary, cases, ranks, answers, _ = score(directory)
        self.assertEqual(summary, json.loads((directory / 'summary.json').read_text()))
        self.assertEqual(sum(map(len, answers.values())), 144)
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
            self.assertIn('| graph_fusion | 26/60 (43.3%) | 22/60 (36.7%) | 22/60 (36.7%) | 16/60 (26.7%) | 8/12', report)
            self.assertIn('| Juniper shed [1] | yes | no | no |', report)
            self.assertIn('| 18 metres [1] | no | yes | no |', report)
            self.assertIn('| UNKNOWN | — | — | yes |', report)

    def test_project_bootstrap(self):
        changes = {'a01': 1, 'a02': -1, 'b01': -1, 'b02': 1}
        self.assertEqual(paired_interval(changes), [0, 0, 0])
