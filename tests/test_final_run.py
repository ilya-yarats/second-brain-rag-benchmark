import json
import unittest

from nq_final.power import exact, power
from nq_final.run import generation, lock_for


class Packets(unittest.TestCase):
    def test_blind_source_fields_and_empty(self):
        docs = {i: dict(title="Page", body=f"Passage {i}", locators=["HIDDEN"]) for i in "abcde"}
        jobs, links = generation({"X": "Which day?"}, {"X": list(docs)}, docs, ["X"])
        self.assertEqual(len(jobs), 2)
        self.assertNotIn("HIDDEN", json.dumps(jobs))
        self.assertEqual(links["main/X"]["sources"], list(docs))
        self.assertEqual(links["empty/X"]["sources"], [])
        self.assertNotIn("Passage", jobs[links["empty/X"]["uid"]][1]["content"])
        for stage in ("baseline", "alternative", "verify"):
            lock = lock_for(stage, jobs, links)
            self.assertEqual(lock["limit"], 5 if stage == "verify" else 128)
            self.assertEqual(lock["model"], "reader3" if stage == "verify" else "g3-7b")
        with self.assertRaises(ValueError):
            generation({"X": "Which day?"}, {"X": list("abbde")}, docs)

    def test_exact_and_power(self):
        self.assertEqual(exact(0, 0), 1)
        self.assertEqual(exact(6, 0), 2/64)
        self.assertEqual(exact(5, 1), 14/64)
        self.assertEqual(exact(1, 5), exact(5, 1))
        self.assertAlmostEqual(power(500, .0325, .01), .6308, places=4)
