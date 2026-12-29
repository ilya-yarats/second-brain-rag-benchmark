"""Send the public questions over HTTP. Only this client sees the answer key."""

import argparse
import json
import re
import time
from pathlib import Path
from urllib.request import Request, urlopen

from benchmark import normalize, percentile, retrieval
from dataio import dataset_id, dump, load


def request(url, question=None):
    body = None if question is None else json.dumps({"question": question}).encode()
    req = Request(url, data=body, headers={"Content-Type": "application/json"})
    start = time.perf_counter_ns()
    with urlopen(req, timeout=60) as response:
        if response.status != 200 or response.geturl() != url:
            raise ValueError("Expected HTTP 200 without redirects")
        raw = response.read()
    elapsed = (time.perf_counter_ns() - start) / 1e6
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError("Expected a JSON object")
    return data, round(elapsed, 3)


def score(case, docs, reply, elapsed):
    status, answer, sources = reply["status"], reply["answer"], reply["sources"]
    if not isinstance(sources, list) or len(sources) > 5:
        raise ValueError("Expected a ranked list of up to five notes")
    ranked, cited = [], []
    for source in sources:
        key = source["id"]
        if key not in docs or key in ranked or type(source["cited"]) is not bool:
            raise ValueError("Invalid note ID, duplicate or citation flag")
        if any(source[field] != docs[key][field] for field in ("title", "body")):
            raise ValueError("Source differs from the public fixture")
        ranked.append(key)
        if source["cited"]:
            cited.append(key)

    if status == "abstained":
        if answer is not None or cited:
            raise ValueError("An abstention must have no answer or citations")
    elif status != "answered" or not isinstance(answer, str) or not answer.strip() or not cited:
        raise ValueError("Expected a cited answer or abstention")

    # Only publish answer text that also occurs verbatim in a public note.
    public_answer = answer
    if answer and not any(answer.casefold() in docs[k]["body"].casefold() for k in ranked):
        public_answer = "[omitted]"
    row = dict(
        id=case["id"],
        status=status,
        answer=public_answer,
        retrieved=ranked,
        cited=cited,
        ms=elapsed,
    )
    gold = set(case["gold"])
    if not gold:
        return dict(row, abstain=int(status == "abstained"))
    exact = normalize(answer or "") == normalize(case["answer"])
    correct = set(cited) == gold
    return dict(
        row,
        complete5=retrieval(ranked, gold)["complete5"],
        em=int(exact),
        citation_complete=int(gold <= set(cited)),
        citations=int(correct),
        grounded=int(exact and correct),
    )


def summarize(rows):
    times = [row["ms"] for row in rows]
    answered = sum(row["status"] == "answered" for row in rows)
    known = sum("em" in row for row in rows)
    scores = ("complete5", "em", "citation_complete", "citations", "grounded", "abstain")
    return dict(
        total=len(rows),
        answerable=known,
        unanswerable=len(rows) - known,
        answered=answered,
        coverage=round(answered / len(rows), 6),
        **{key: sum(row.get(key, 0) for row in rows) for key in scores},
        p50_ms=percentile(times, 0.50),
        p95_ms=percentile(times, 0.95),
    )


def evaluate(url):
    docs, cases = load()
    info, _ = request(url + "/api/status")
    if info["ready"] is not True or info["notes"] != len(docs):
        raise ValueError("Service must be ready with the public corpus")
    metadata = {key: info[key] for key in ("mode", "model", "retriever")}
    if info["mode"] not in ("extractive", "generative") or not all(
        re.fullmatch(r"[\w][\w .+():·-]{0,80}(?:/[\w.-]+)?", name) for name in metadata.values()
    ):
        raise ValueError("Expected public model and retriever names")
    rows = []
    for case in cases:
        try:
            reply, elapsed = request(url + "/api/ask", case["query"])
            rows.append(score(case, docs, reply, elapsed))
        except (OSError, ValueError, KeyError, TypeError) as exc:
            raise ValueError(f"Case {case['id']} failed ({exc})") from exc
    return dict(dataset=dataset_id(), **metadata, summary=summarize(rows), cases=rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--url", default="http://127.0.0.1:8000")
    parser.add_argument("--out", type=Path, default=Path("run/service.json"))
    parser.add_argument("--min-grounded", type=int, default=0)
    parser.add_argument("--min-abstain", type=int, default=0)
    args = parser.parse_args()
    if min(args.min_grounded, args.min_abstain) < 0:
        parser.error("Minimum counts must be nonnegative")
    try:
        report = evaluate(args.url.rstrip("/"))
        args.out.parent.mkdir(parents=True, exist_ok=True)
        dump(args.out, report)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(2, f"Evaluation failed ({exc})\n")
    stats = report["summary"]
    print(json.dumps(stats, indent=2))
    if stats["grounded"] < args.min_grounded or stats["abstain"] < args.min_abstain:
        parser.exit(1, "Quality floor missed. See the saved report.\n")


if __name__ == "__main__":
    main()
