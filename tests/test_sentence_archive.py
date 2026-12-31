"""Rebuild all archived decisions and both views from recorded calls."""
import unittest

from nq_200 import load
from nq_sentence import OUT
from nq_sentence.design import PREV
from nq_sentence.paired import ARMS
from nq_sentence.score import replay
from nq_sentence.summary import summary
from nq_sentence.tables import results


class ArchivedStudy(unittest.TestCase):
    def test_frozen_comparison(self):
        rows, metrics = replay()
        self.assertEqual(2080, len(rows))
        self.assertEqual(sum(metrics["calls"].values()), 654)
        self.assertEqual(metrics["agreement"]["agreed_new"], 301)
        self.assertEqual(metrics["agreement"]["new"], 321)
        self.assertEqual(metrics["agreement"]["reused"], 263)
        self.assertEqual((OUT / "TABLES.md").read_text(), results(metrics))
        self.assertEqual((OUT / "report.ru.html").read_text(), summary(metrics))
        expected = {
            "3b": [(136, 47, 31, 27, 27), (72, 6, 19, 21, 20),
                   (72, 5, 19, 20, 20), (74, 5, 19, 22, 22)],
            "7b": [(117, 9, 31, 40, 40), (88, 5, 23, 32, 28),
                   (87, 5, 21, 33, 33), (93, 4, 24, 34, 34)]}
        for m in expected:
            self.assertFalse(metrics["models"][m]["better"])
            for arm, counts in zip(ARMS, expected[m], strict=True):
                subset = [r for r in rows if r["arm"] == arm and r["model"] == m]
                self.assertFalse(any(r["delivered"] for r in subset if r["kind"] == "empty"))
                main = [r for r in subset if r["kind"] == "main"]
                self.assertEqual(len(main), 200)
                values = [sum(r[field] for r in main) for field in ("delivered", "harm", "unclear", "benefit")]
                values.append(sum(r["benefit"] and r["excerpt"] == "S" for r in main))
                self.assertEqual(tuple(values), counts)

    def test_slices_and_immutable_proposals(self):
        rows, selections = [load(OUT / f"{n}.json") for n in ("decisions", "selections")]
        docs = load(PREV / "passages.json")
        for m in ("3b", "7b"):
            p = load(PREV / f"parsed-{m}.json")
            for r in rows:
                if r["model"] != m:
                    continue
                origin = p[r["kind"] + "/base/" + r["k"]]
                for field in ("uid", "pid", "answer"):
                    self.assertEqual(r[field], origin[field])
                if r["pid"] is None:
                    self.assertFalse(r["delivered"] or r["offsets"])
                    continue
                body = docs[r["pid"]]["body"]
                link = selections[m][r["kind"] + "/" + r["k"]]
                spans, choice = link["spans"], link["choice"]
                self.assertEqual("".join(body.split()),
                                 "".join("".join(body[i:j].split()) for i, j in spans))
                if r["arm"] in {"base", "paragraph"}:
                    self.assertEqual(r["offsets"], [0, len(body)])
                elif choice is None:
                    self.assertEqual((r["status"], r["offsets"]), ("invalid_id", None))
                else:
                    around = r["arm"] == "neighbors"
                    visible = spans[max(choice-1-around, 0):choice+around]
                    self.assertEqual(r["offsets"], [visible[0][0], visible[-1][1]])
