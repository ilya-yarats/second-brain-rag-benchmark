import io
import json
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path
from unittest.mock import patch

import dataio
from service import evaluate


class ServiceEvaluation(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cases = dataio.load()
        cls.cases = {q["id"]: q for q in cases}

    def response(self, answer=None, retrieved=(), cited=()):
        return dict(
            status="answered" if answer else "abstained",
            answer=answer,
            sources=[dict(self.docs[key], cited=key in cited) for key in retrieved],
        )

    def test_answer_and_citation_scores_are_independent(self):
        case = self.cases["a05"]
        both = case["gold"]
        for ids, complete, exact in [(both, 1, 1), (both[:1], 0, 0), (both + ["A03"], 1, 0)]:
            reply = self.response(case["answer"].upper(), both + ["A03"], ids)
            row = evaluate.score(case, self.docs, reply, 1)
            self.assertEqual((row["complete5"], row["em"]), (1, 1))
            self.assertEqual((row["citation_complete"], row["citations"]), (complete, exact))
            self.assertEqual(row["grounded"], exact)

    def test_abstentions_have_separate_denominators(self):
        rows = [
            evaluate.score(self.cases["a01"], self.docs, self.response(), 1),
            evaluate.score(self.cases["a06"], self.docs, self.response(), 3),
            evaluate.score(
                self.cases["a06"], self.docs, self.response("private output", ["A01"], ["A01"]), 2
            ),
        ]
        self.assertEqual(rows[2]["answer"], "[omitted]")
        stats = evaluate.summarize(rows)
        self.assertEqual((stats["answerable"], stats["unanswerable"], stats["abstain"]), (1, 2, 1))
        self.assertEqual(stats["grounded"], 0)
        self.assertEqual(stats["coverage"], 0.333333)
        self.assertEqual((stats["p50_ms"], stats["p95_ms"]), (2, 3))

    def test_reject_bad_provenance_and_inconsistent_status(self):
        valid = self.response("eighteen metres", ["A01"], ["A01"])
        source = valid["sources"][0]
        invalid = [
            dict(valid, status="abstained"),
            dict(valid, answer=" "),
            dict(valid, sources=[]),
            dict(valid, sources=[source, source]),
        ]
        for change in ({"id": "bad"}, {"body": "unseen note"}, {"cited": 1}, {"cited": False}):
            invalid.append(dict(valid, sources=[source | change]))
        for reply in invalid:
            with self.subTest(reply=reply), self.assertRaises(ValueError):
                evaluate.score(self.cases["a01"], self.docs, reply, 1)

    def test_only_questions_cross_http_boundary_and_bad_reply_stops_run(self):
        status = dict(ready=True, mode="generative", model="Qwen", retriever="BM25", notes=60)

        def fake(req, timeout):
            body = status
            if req.full_url.endswith("/api/ask"):
                data = json.loads(req.data)
                self.assertEqual(data, {"question": self.cases["a01"]["query"]})
                body = self.response("without citation")
            reply = io.BytesIO(json.dumps(body).encode())
            reply.status, reply.geturl = 200, lambda: req.full_url
            return reply

        with patch.object(evaluate, "urlopen", fake), self.assertRaisesRegex(ValueError, "a01"):
            evaluate.evaluate("http://localhost")

    def test_cli_writes_report_even_when_quality_gate_fails(self):
        report = {"summary": {"grounded": 2, "abstain": 1}}
        with (
            tempfile.TemporaryDirectory() as root,
            patch.object(evaluate, "evaluate", return_value=report),
        ):
            path = Path(root) / "run" / "test.json"
            for grounded, abstain, passed in [(2, 1, True), (3, 1, False), (2, 2, False)]:
                argv = [
                    "evaluate",
                    "--out",
                    str(path),
                    "--min-grounded",
                    str(grounded),
                    "--min-abstain",
                    str(abstain),
                ]
                with (
                    patch("sys.argv", argv),
                    redirect_stdout(io.StringIO()),
                    redirect_stderr(io.StringIO()),
                ):
                    if passed:
                        evaluate.main()
                    else:
                        with self.assertRaises(SystemExit) as err:
                            evaluate.main()
                        self.assertEqual(err.exception.code, 1)
                    self.assertEqual(json.loads(path.read_text()), report)
                    path.unlink()


if __name__ == "__main__":
    unittest.main()
