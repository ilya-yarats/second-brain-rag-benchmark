import json
import unittest

from dataio import ROOT
from report import score, paired_interval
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

    def test_project_bootstrap(self):
        changes = {'a01': 1, 'a02': -1, 'b01': -1, 'b02': 1}
        self.assertEqual(paired_interval(changes), [0, 0, 0])
