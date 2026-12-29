"""Exercise one real CPU prediction and follow its telemetry through Compose."""

import json
import re
import time
from http.client import HTTPException
from urllib.parse import urlencode
from urllib.request import ProxyHandler, Request, build_opener

API = "http://127.0.0.1:8000"
PROMETHEUS = "http://127.0.0.1:9090"
JAEGER = "http://127.0.0.1:16686"
GRAFANA = "http://127.0.0.1:3000"
PROXY = GRAFANA + "/api/datasources/proxy/uid/sb-prometheus"
QUESTION = "How far before the tightest bend is the first listening post at Cinder Loop?"
ANSWER = "eighteen metres"
OPENER = build_opener(ProxyHandler({}))


def fetch(url, payload=None):
    body = json.dumps(payload).encode() if payload else None
    headers = {"Content-Type": "application/json"} if payload else {}
    with OPENER.open(Request(url, body, headers), timeout=5) as response:
        return response.read()


def require(condition, message):
    if not condition:
        raise AssertionError(message)


def sample(host, query):
    url = host + "/api/v1/query?" + urlencode({"query": query})
    rows = json.loads(fetch(url))["data"]["result"]
    require(len(rows) == 1, f"Expected one sample for {query}")
    return float(rows[0]["value"][1])


def wait(deadline, description, check):
    while True:
        try:
            check()
            print(f"OK  {description}", flush=True)
            return
        except (OSError, HTTPException, AssertionError, ValueError, KeyError) as exc:
            if time.monotonic() >= deadline:
                raise SystemExit(
                    f"Timed out waiting for {description}. Last failure was {exc}"
                ) from exc
            time.sleep(1)


def ready():
    require(json.loads(fetch(API + "/health/ready"))["ready"], "Reader unavailable")
    fetch(JAEGER + "/")
    require(sample(PROMETHEUS, 'up{job="second-brain"}') == 1, "Scrape failed")
    dashboard = json.loads(fetch(GRAFANA + "/api/dashboards/uid/second-brain"))["dashboard"]
    require(dashboard["uid"] == "second-brain" and dashboard["panels"], "Dashboard missing")


def check_trace(trace_id):
    raw = fetch(JAEGER + "/api/traces/" + trace_id)
    require(QUESTION.encode() not in raw and ANSWER.encode() not in raw, "Raw text in trace")
    traces = json.loads(raw)["data"]
    require(len(traces) == 1 and traces[0]["traceID"].zfill(32) == trace_id, "Trace ID mismatch")
    names = {span["operationName"] for span in traces[0]["spans"]}
    require({"ask", "retrieval", "generation", "verification"} <= names, f"Partial trace {names}")


def check_metrics(previous):
    query = 'sb_requests_total{job="second-brain",outcome="answered"}'
    for host in (PROMETHEUS, PROXY):
        require(sample(host, query) > previous, f"{host} has not seen the answered request")
    metrics = fetch(API + "/metrics")
    require(
        QUESTION.encode() not in metrics and ANSWER.encode() not in metrics, "Raw text in metrics"
    )


def main():
    deadline = time.monotonic() + 90
    wait(deadline, "reader, Jaeger, scrape and Grafana dashboard", ready)
    previous = json.loads(fetch(API + "/api/status"))["answered"]
    reply = json.loads(fetch(API + "/api/ask", {"question": QUESTION}))
    require(reply["status"] == "answered" and reply["answer"] == ANSWER, "Unexpected prediction")
    require([s["id"] for s in reply["sources"] if s["cited"]] == ["A01"], "Wrong citation")
    trace_id = reply["trace_id"]
    require(re.fullmatch("[0-9a-f]{32}", trace_id), "Malformed trace ID")
    wait(deadline, "answer, citation and four linked spans", lambda: check_trace(trace_id))
    wait(deadline, "counter in Prometheus and Grafana", lambda: check_metrics(previous))


if __name__ == "__main__":
    main()
