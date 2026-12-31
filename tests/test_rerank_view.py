import base64
import hashlib
import json
import unittest

from nq_200 import load
from nq_pilot import digest
from nq_rerank import ARMS, OUT, PANELS
from nq_rerank.view import panel, sources, render


class RerankViewer(unittest.TestCase):
    def setUp(self):
        self.payload = '</ScRiPt><img src=x onerror="alert(1)"> & __DATA__'
        self.docs = {}
        for i in range(21):
            body = f"{i} " + self.payload + " word" * 16
            loc = dict(url="https://en.wikipedia.org/w/index.php?title=A&oldid=123",
                       title="A", candidate=i)
            self.docs[digest(body)[:20]] = dict(title="A", body=body, locators=[loc])
        ids = list(self.docs)
        arms = {name: ids[:20] for name in ARMS}
        arms["learned"] = [ids[19], *ids[:19]]
        self.rows = {name: dict(question=self.payload, arms=arms, target=target)
                     for name, target in dict(gain=ids[19], loss=ids[4], kept=ids[1],
                                              low=ids[8], outside=ids[20], null=None).items()}

    def test_counts_and_order(self):
        data = panel(self.rows)
        self.assertEqual((data["n"], data["baseline"], data["outside"]), (5, 2, 1))
        self.assertEqual(data["counts"]["learned"], dict(hits=2, gain=1, loss=1, low=1))
        self.assertEqual(data["counts"]["dense"], dict(hits=2, gain=0, loss=0, low=2))
        self.assertEqual(data, panel(dict(reversed(self.rows.items()))))
        for row in data["cases"]:
            self.assertEqual(row["event"]["learned"], row["id"])
            for method in ARMS:
                self.assertEqual([row["ids"][i] for i in row["arms"][method]],
                                 self.rows[row["id"]]["arms"][method])

    def test_frozen_panels_match_metrics_and_paired_ids(self):
        for name in PANELS:
            data = panel(load(OUT / f"{name}-decisions.json"))
            metrics = load(OUT / f"{name}-metrics.json")
            self.assertEqual(len(data["cases"]), metrics["total"])
            self.assertEqual(data["n"], metrics["n"])
            self.assertEqual(data["outside"], metrics["n"] - metrics["reachable"])
            self.assertEqual(data["baseline"], metrics["arms"]["baseline"]["hits"])
            for method, totals in data["counts"].items():
                self.assertEqual(totals["hits"], metrics["arms"][method]["hits"])
                self.assertEqual(totals["low"] + totals["gain"], metrics["opportunities"])
                for event, key in (("gain", "gains"), ("loss", "losses")):
                    ids = [r["id"] for r in data["cases"] if r["event"][method] == event]
                    self.assertEqual(ids, metrics["comparisons"][method][key])
                    self.assertEqual(len(ids), totals[event])

    def test_reject_different_candidates_and_missing_targets(self):
        data = panel(self.rows)
        self.docs.pop(self.rows["outside"]["target"])
        with self.assertRaisesRegex(ValueError, "source"):
            sources(self.docs, [data])
        for bad in (list(self.docs)[:19], list(self.docs)[:19] + [next(iter(self.docs))],
                    list(self.docs)[:19] + ["a"*20]):
            self.rows["gain"]["arms"]["dense"] = bad
            with self.assertRaisesRegex(ValueError, "permutation"):
                panel(self.rows)

    def test_script_policy_and_links(self):
        data = panel(self.rows)
        page = render(dict(reserve=data, docs=sources(self.docs, [data])))
        raw = page.split('id="data">')[1].split("</script>")[0]
        self.assertNotIn("<", raw)
        self.assertEqual(json.loads(raw)["reserve"]["cases"][0]["question"], self.payload)
        script = page.split("<script>")[1].split("</script>")[0]
        signature = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        self.assertIn("script-src 'sha256-" + signature + "'", page)
        for unsafe in ("innerHTML", "document.write", "eval(", "fetch(", "<script src", "title=A&"):
            self.assertNotIn(unsafe, page)
        loc = next(iter(self.docs.values()))["locators"][0]
        for url in ("javascript:alert(1)", "https://en.wikipedia.org/w/index.php?oldid=١"):
            loc["url"] = url
            with self.assertRaises(ValueError):
                sources(self.docs, [data])
