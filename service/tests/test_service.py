"""API contract, privacy boundaries, overload and evidence failure modes."""

import json
import os
import unittest
from threading import Event
from unittest.mock import patch

from fastapi.testclient import TestClient
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter

from dataio import DATA
from reader import parse
from service.app import create_app
from service.engine import Engine, check_evidence, linked_pair


class Reader:
    name = "Test"
    retriever = "Fixed"

    def read(self, question, context, docs):
        return parse("eighteen metres [1]", context)


class TestEngine(Engine):
    def __init__(self):
        self.reader = Reader()
        self.mode = "extractive"
        self.docs = {row["id"]: row for row in json.loads((DATA / "notes.json").read_text())}
        self.rank = lambda q: ["A01", "A02"]


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.enterContext(patch.dict(os.environ, {"OTEL_EXPORTER_OTLP_TRACES_ENDPOINT": ""}))
        self.engine = TestEngine()

    def client(self, **kwargs):
        app = create_app(lambda: self.engine, **kwargs)
        return self.enterContext(TestClient(app))

    def test_healthy_and_static(self):
        client = self.client()
        for path in ("/health/live", "/health/ready", "/", "/static/app.js", "/static/style.css"):
            self.assertEqual(client.get(path).status_code, 200)
        self.assertIn("frame-ancestors 'none'", client.get("/").headers["content-security-policy"])
        self.assertEqual(client.get("/data/cases.json").status_code, 404)
        self.assertIsNone(client.get("/api/status").json()["p95_ms"])

    def test_bad_payloads_are_private_and_do_not_reach_the_reader(self):
        c = self.client()
        for body in (
            {},
            {"question": "  "},
            {"question": "q" * 501},
            {"question": 7},
            {"question": "secret", "answer": "secret"},
            {"question": ["secret"]},
        ):
            response = c.post("/api/ask", json=body)
            self.assertEqual(response.status_code, 422)
            self.assertNotIn("secret", response.text)
        self.assertEqual(c.get("/api/status").json()["requests"], 0)

    def test_telemetry_and_response(self):
        c = self.client()
        exporter = InMemorySpanExporter()
        c.app.state.monitor.provider.add_span_processor(SimpleSpanProcessor(exporter))
        private = "customer-input-for-test"
        r = c.post("/api/ask", json={"question": private}).json()
        self.assertEqual(r["status"], "answered")
        self.assertEqual(r["answer"], "eighteen metres")
        self.assertEqual([s["cited"] for s in r["sources"]], [True, False])
        self.assertRegex(r["trace_id"], "^[0-9a-f]{32}$")
        spans = exporter.get_finished_spans()
        self.assertCountEqual(
            [s.name for s in spans], ["ask", "retrieval", "generation", "verification"]
        )
        self.assertEqual({s.context.trace_id for s in spans}, {int(r["trace_id"], 16)})
        self.assertTrue(all(s.parent.span_id == spans[-1].context.span_id for s in spans[:-1]))
        stats = c.get("/api/status").json()
        self.assertEqual(stats["p95_ms"], r["latency_ms"])
        metrics = c.get("/metrics").text
        self.assertIn('sb_requests_total{outcome="answered"} 1.0', metrics)
        self.assertIn('sb_duration_seconds_count{stage="total"} 1.0', metrics)
        self.assertIn('sb_evidence_total{result="supported"} 1.0', metrics)
        for value in [stats, metrics, [s.to_json() for s in spans]]:
            for phrase in [private, r["answer"], r["sources"][0]["body"]]:
                self.assertNotIn(phrase, str(value))

    def test_wrong_citation_blocks_answer(self):
        c = self.client()
        self.engine.reader.read = lambda *args: ("eighteen metres", {"A02"})
        r = c.post("/api/ask", json={"question": "Distance?"}).json()
        self.assertEqual(r["status"], "abstained")
        self.assertIsNone(r["answer"])
        self.assertFalse(any(s["cited"] for s in r["sources"]))
        self.assertIn('sb_evidence_total{result="missing_span"} 1.0', c.get("/metrics").text)

    def test_evidence_policy(self):
        docs = {"B17": {"body": "See recovery drills."}, "B19": {"body": "Wait 90 minutes."}}
        for text, result in [
            ("UNKNOWN", "no_answer"),
            ("90 minutes", "missing_citation"),
            ("90 minutes [0]", "invalid_citation"),
            ("90 minutes [3]", "invalid_citation"),
            ("0 minutes [2]", "missing_span"),
            ("90 minutes [1]", "missing_span"),
            ("90 minutes [1] [2]", "supported"),
            ("90 minutes [2]", "supported"),
        ]:
            # An omitted bridge is only detectable against labels.
            answer, cited = parse(text, list(docs))
            self.assertEqual(check_evidence(answer, cited, list(docs), docs), result)

    def test_inference_failure_redacted_and_recoverable(self):
        c = self.client()
        exporter = InMemorySpanExporter()
        c.app.state.monitor.provider.add_span_processor(SimpleSpanProcessor(exporter))
        with patch.object(self.engine.reader, "read", side_effect=RuntimeError("secret")):
            r = c.post("/api/ask", json={"question": "secret"})
        self.assertEqual(r.status_code, 503)
        self.assertNotIn("secret", r.text)
        self.assertTrue(all("secret" not in s.to_json() for s in exporter.get_finished_spans()))
        self.assertEqual(c.post("/api/ask", json={"question": "Distance?"}).status_code, 200)
        self.assertEqual(c.get("/api/status").json()["errors"], 1)

    def test_timeout_does_not_release_busy_worker(self):
        block = Event()
        c = self.client(capacity=1, timeout=0.05)
        try:
            self.engine.reader.read = lambda *args: (block.wait(5) and "UNKNOWN", set())
            r = c.post("/api/ask", json={"question": "One?"})
            self.assertEqual(r.status_code, 504)
            self.assertEqual(c.get("/health/live").status_code, 200)
            self.assertIn("sb_inflight 1.0", c.get("/metrics").text)
            self.assertEqual(c.post("/api/ask", json={"question": "Two?"}).status_code, 429)
            self.assertEqual(c.get("/api/status").json()["errors"], 2)
        finally:
            block.set()

    def test_dashboard_history_bounded(self):
        monitor = self.client().app.state.monitor
        for number in range(101):
            monitor.record("answered", number / 1000)
        summary = monitor.snapshot()
        self.assertEqual(summary["requests"], 101)
        self.assertEqual(summary["p95_ms"], 95)
        self.assertEqual(len(summary["recent_ms"]), 100)


class PairTests(unittest.TestCase):
    def setUp(self):
        self.docs = {
            "x": dict(title="Routing", body="Garden waste goes to Flint Square.", links=["y"]),
            "y": dict(title="Parking", body="Flint Square has four delivery bays.", links=[]),
        }
        self.query = "How many delivery bays are at the destination for garden waste?"

    def test_distinct_query_terms_and_shared_phrase(self):
        self.assertEqual(linked_pair(self.query, ["x", "y"], self.docs), ("x", "y"))
        self.assertIsNone(linked_pair(self.query, ["x"], self.docs))
        self.docs["x"]["links"] = []
        self.assertIsNone(linked_pair(self.query, ["x", "y"], self.docs))

    def test_weak_ambiguous_or_explicit_match_stays_separate(self):
        self.assertIsNone(linked_pair("Where is garden waste delivery?", ["x", "y"], self.docs))
        self.assertIsNone(linked_pair(self.query + " Flint Square", ["x", "y"], self.docs))
        self.docs["z"] = dict(self.docs["y"], links=["x"])
        self.assertIsNone(linked_pair(self.query, ["x", "y", "z"], self.docs))
