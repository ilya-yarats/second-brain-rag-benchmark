"""Re-score every public HTTP result using the public fixture."""

import json
import unittest
from pathlib import Path

from dataio import dataset_id, load
from service.evaluate import score, summarize

REPORTS = Path(__file__).resolve().parents[2] / "results/service"


class Reports(unittest.TestCase):
    def test_saved_results(self):
        docs, cases = load()
        for name in ("extractive", "loose", "paired", "generative", "source-first"):
            with self.subTest(name=name):
                result = json.loads((REPORTS / (name + ".json")).read_text())
                self.assertEqual(result["dataset"], dataset_id())
                self.assertEqual(len(result["cases"]), len(cases))
                rows = []
                for case, row in zip(cases, result["cases"]):
                    sources = [dict(docs[k], cited=k in row["cited"]) for k in row["retrieved"]]
                    payload = dict(status=row["status"], answer=row["answer"], sources=sources)
                    calculated = score(case, docs, payload, row["ms"])
                    self.assertEqual(row, calculated)
                    rows.append(calculated)
                self.assertEqual(result["summary"], summarize(rows))
