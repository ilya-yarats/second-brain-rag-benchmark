import base64
import hashlib
import json
import unittest

from nq_200 import load
from nq_inpage import OUT
from nq_inpage.view import panel, render
from nq_pilot import digest


class InPageViewer(unittest.TestCase):
    def setUp(self):
        self.payload = '</sCrIpT><img onerror="alert(1)" src=x> & __DATA__'
        self.docs = {}
        for n in range(6):
            body = f"{n} " + self.payload + " word" * 16
            loc = dict(url="https://en.wikipedia.org/w/index.php?title=A&oldid=123",
                       title="A", candidate=n)
            self.docs[digest(body)[:20]] = dict(title="A", body=body, locators=[loc])
        ids = list(self.docs)
        first, last = ids[:5], [ids[-1], *ids[:4]]

        def case(target, stage, rank):
            arms = dict(baseline=first, page=last, fusion=first, **{"global": last})
            return dict(target=target, group="answer" if target else "null", extra=1,
                        question=self.payload, stage=stage, expanded_rank=rank, arms=arms)

        self.rows = dict(gain=case(ids[-1], "outside", 1), loss=case(ids[4], "hit", 6),
                         kept=case(ids[2], "hit", 4), control=case(None, "null", None))
        self.rows["low"] = dict(case(ids[-1], "ranked", 9),
                                arms={k: first for k in self.rows["kept"]["arms"]})

    def test_gains_losses_and_nulls(self):
        data = panel(self.rows, self.docs)
        self.assertEqual((data["n"], data["baseline"]), (4, 2))
        self.assertEqual(data["counts"]["page"], dict(hits=2, gain=1, loss=1, low=1))
        self.assertEqual(data["counts"]["fusion"], dict(hits=2, gain=0, loss=0, low=0))
        self.assertEqual(data["counts"]["global"], dict(hits=2, gain=1, loss=1, low=0))
        self.assertEqual(len(data["cases"]), 5)
        self.assertEqual(data, panel(dict(reversed(self.rows.items())), self.docs))

    def test_frozen_panels_match_paired_counts_and_ids(self):
        for name in ("fresh", "old"):
            data = panel(load(OUT / f"{name}-decisions.json"), load(OUT / f"{name}-passages.json"))
            scores = load(OUT / f"{name}-metrics.json")
            self.assertEqual(len(data["cases"]), scores["total"])
            self.assertEqual(data["n"], scores["n"])
            self.assertEqual(data["baseline"], scores["arms"]["baseline"]["hits"])
            for method, totals in data["counts"].items():
                self.assertEqual(totals["hits"], scores["arms"][method]["hits"])
                for outcome, field in (("gain", "gains"), ("loss", "losses")):
                    ids = [r["id"] for r in data["cases"] if r["event"].get(method) == outcome]
                    self.assertEqual(ids, scores["comparisons"][method][field])
                    self.assertEqual(len(ids), totals[outcome])

    def test_untrusted_text_and_script_policy(self):
        page = render(panel(self.rows, self.docs))
        raw = page.split('id="data">')[1].split("</script>")[0]
        self.assertNotIn("<", raw)
        self.assertEqual(json.loads(raw)["cases"][0]["question"], self.payload)
        script = page.split("<script>")[1].split("</script>")[0]
        signature = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + signature + "'", page)
        for unsafe in ("innerHTML", "document.write", "eval(", "fetch(", "<script src", "title=A&"):
            self.assertNotIn(unsafe, page)

    def test_invalid_source_and_drift(self):
        row = self.rows["gain"]
        with self.assertRaisesRegex(ValueError, "rank"):
            panel({"bad": dict(row, expanded_rank=6)}, self.docs)
        with self.assertRaisesRegex(ValueError, "target"):
            panel({"bad": dict(row, group="null")}, self.docs)
        loc = self.docs[row["target"]]["locators"][0]
        prefix = "https://en.wikipedia.org/w/index.php?oldid="
        for url in ["javascript:alert(1)", prefix + "4&oldid=1", prefix + "١", prefix + "3x"]:
            loc["url"] = url
            with self.assertRaises(ValueError):
                panel(self.rows, self.docs)
