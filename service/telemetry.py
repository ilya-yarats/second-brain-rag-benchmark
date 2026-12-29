"""One registry per process. Never export query text, note text or exception messages."""

import math
import os
from collections import Counter as Counts
from collections import deque
from contextlib import contextmanager
from time import monotonic, perf_counter

from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor
from prometheus_client import CollectorRegistry, Counter, Gauge, Histogram

from service.engine import REASONS


class Monitor:
    def __init__(self):
        self.started = monotonic()
        self.registry = registry = CollectorRegistry()
        self.requests = Counter(
            "sb_requests", "Completed valid asks.", ["outcome"], registry=registry
        )
        self.evidence = Counter(
            "sb_evidence", "Reader checks before serving.", ["result"], registry=registry
        )
        self.duration = Histogram(
            "sb_duration_seconds",
            "Wall time in each pipeline stage.",
            ["stage"],
            buckets=(
                0.0001,
                0.0005,
                0.001,
                0.005,
                0.01,
                0.025,
                0.05,
                0.1,
                0.25,
                0.5,
                1,
                2,
                5,
                10,
                30,
            ),
            registry=registry,
        )
        self.inflight = Gauge(
            "sb_inflight", "Queued and running inference tasks.", registry=registry
        )
        self.ready = Gauge("sb_ready", "Reader and index initialized.", registry=registry)
        for outcome in ("answered", "abstained", "error"):
            self.requests.labels(outcome)
        for result in (*REASONS, "supported"):
            self.evidence.labels(result)
        for name in ("total", "retrieval", "generation", "verification"):
            self.duration.labels(name)
        self.recent = deque(maxlen=100)
        self.counts = Counts()
        self.provider = TracerProvider(resource=Resource({"service.name": "second-brain"}))
        if endpoint := os.environ.get("OTEL_EXPORTER_OTLP_TRACES_ENDPOINT"):
            exporter = OTLPSpanExporter(endpoint=endpoint, timeout=3)
            self.provider.add_span_processor(
                BatchSpanProcessor(exporter, schedule_delay_millis=500)
            )
        self.tracer = self.provider.get_tracer("second-brain")

    def span(self, name):
        return self.tracer.start_as_current_span(
            name, record_exception=False, set_status_on_exception=False
        )

    def predict(self, engine, question):
        timings = {}

        @contextmanager
        def stage(name):
            with self.span(name):
                start = perf_counter()
                try:
                    yield
                finally:
                    elapsed = perf_counter() - start
                    self.duration.labels(name).observe(elapsed)
                    timings[name + "_ms"] = round(elapsed * 1000, 3)

        payload, check = engine.ask(question, stage)
        return {**payload, **timings}, check

    def record(self, outcome, elapsed):
        # Only the event loop thread mutates the dashboard history.
        self.requests.labels(outcome).inc()
        self.duration.labels("total").observe(elapsed)
        self.counts[outcome] += 1
        self.recent.append(round(elapsed * 1000, 3))

    def snapshot(self):
        samples = list(self.recent)
        return dict(
            uptime_s=int(monotonic() - self.started),
            requests=self.counts.total(),
            answered=self.counts["answered"],
            abstained=self.counts["abstained"],
            errors=self.counts["error"],
            recent_ms=samples,
            p95_ms=sorted(samples)[math.ceil(len(samples) * 0.95) - 1] if samples else None,
        )
