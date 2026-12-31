"""Broken archives must fail closed before a score can be reported."""
import copy
import unittest
from unittest.mock import patch

from nq_200 import load
from nq_generation import OUT
from nq_generation.audit import observations
from nq_generation.design import requests
from nq_generation.interpret import interpret
from nq_generation.score import replay
from nq_generation.tables import figure, text


class Observations(unittest.TestCase):
    def test_coverage_and_order(self):
        stage = "diagnostic"
        packets, mapping = requests(stage)
        saved = load(OUT / "diagnostic.json")
        self.assertEqual(len(observations(stage, packets, mapping)), 470)
        for change in ("missing", "duplicate", "order", "hash", "length"):
            obj = copy.deepcopy(saved)
            blocks = obj["blocks"]
            if change == "missing":
                blocks.pop()
            elif change == "duplicate":
                blocks.append(blocks[0])
            elif change == "order":
                blocks.reverse()
            elif change == "hash":
                obj["config"]["rendered"] = "changed"
            else:
                next(iter(blocks[0]["results"].values()))["ids"] = list(range(49))
            with patch("nq_generation.audit.load",
                       side_effect=lambda path: obj if path.name == "diagnostic.json" else load(path)):
                with self.assertRaises(ValueError, msg=change):
                    observations(stage, packets, mapping)

    def test_frozen_tables(self):
        rows, data = replay()
        self.assertEqual(len(rows), 4160)
        self.assertEqual(len(data["arms"]), 14)
        self.assertEqual(len(data["intervals"]["pairs"]), 16)
        self.assertEqual(data["retrieval"]["top5"], 107)
        self.assertEqual(data["retrieval"]["availability"]["S"], 77)
        self.assertEqual(data["old"]["refusals"]["S"], 64)
        self.assertEqual(sum(data["old"]["prefix"].values()), 14)
        self.assertEqual(data["old"]["prefix_benefit"], 4)
        self.assertTrue(data["device"]["timing_gate"])
        for arm, by_arm in data["arms"].items():
            total = by_arm["total"]
            self.assertEqual(sum(total["outcomes"].values()), 200)
            self.assertEqual(sum(total["support"].values()), total["delivered"])
            self.assertEqual(total["reference"], 160)
            self.assertEqual(total["benefit"], data["intervals"]["arms"][arm]["benefit"]["count"])
            self.assertEqual(total["support"]["N"], data["intervals"]["arms"][arm]["harm"]["count"])
            self.assertTrue(total["joint"] <= total["benefit"] <= total["exact"] <= 160)
            self.assertEqual(by_arm["controls"]["empty"]["delivered"], 0)
            self.assertEqual(by_arm["controls"]["remove"]["hits"], 0)
            self.assertEqual(by_arm["controls"]["intact"]["hits"], 20)
            self.assertEqual(sum(r["n"] for r in by_arm["strata"].values()), 200)
        self.assertEqual((OUT / "answers.svg").read_text(), figure(data))
        self.assertEqual((OUT / "TABLES.md").read_text(), text(data, load(OUT / "interpretation.json")["counts"]))
        interpret()
