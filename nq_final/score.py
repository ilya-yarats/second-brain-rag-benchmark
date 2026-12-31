"""Replay the 2×2 Natural Questions transfer study from frozen local files."""
import argparse
from collections import Counter

from nq_200 import fingerprint, freeze, load, norm, require
from nq_200.score import grade, location, ratio
from nq_pilot import digest
from . import ARMS, OUT, SEARCH
from .audit import cards_for, readings
from .paired import evaluate as paired
from .retrieval import evaluate as retrieval
from .run import STAGES, archived, proposals


def status(state, verified, verdict):
    if state != "answer":
        return state
    require(verdict in ("S", "N", "U", "invalid"), "Missing verdict")
    if not verified or verdict == "S":
        return "delivered"
    return {"N": "unsupported", "U": "ambiguous", "invalid": "invalid_verdict"}[verdict]


def assess(parsed, keys, docs, links, votes, judgments, search):
    rows = []
    for name, record in sorted(parsed.items()):
        path, kind, k = name.split("/")
        ref = keys[k]
        method = "bm25" if path == "baseline" else search["selected"]
        candidate = record["state"] == "answer"
        pid, answer, jid = record["pid"], record["answer"], record["judge"]
        cid = links.get(name)
        require(bool(pid) == bool(cid) == bool(jid) == candidate, "Evidence routing")
        verdict = grade(judgments[jid]["raw"]) if candidate else None
        support = votes[cid]["label"] if candidate else None
        correct_source = candidate and location(docs[pid], ref)
        exact_text = bool(answer and ref["answer"] and norm(answer) == norm(ref["answer"]))
        position = search["positions"][method][k] if kind == "main" else None
        arms = ("baseline", "check") if path == "baseline" else ("search", "combined")
        for arm in arms:
            filtered = arm in {"check", "combined"}
            state = status(record["state"], filtered, verdict)
            kept = state == "delivered"
            benefit = kept and support == "S" and exact_text
            uncertain = kept and support == "U"
            harm = kept and support == "N"
            rows.append(dict(k=k, kind=kind, arm=arm, method=method, group=ref["group"],
                             uid=record["uid"], pid=pid, source=record["source"],
                             stop=record["stop"], answer=answer, proposal=record["state"],
                             verdict=verdict if filtered else None, judge=jid if filtered else None,
                             card=cid, full=support, status=state, delivered=kept,
                             accepted=kept and correct_source, hit=bool(position), rank=position,
                             exact=kept and exact_text, benefit=benefit, joint=benefit and correct_source,
                             unclear=uncertain, harm=harm, harm_or_unclear=harm or uncertain))
    return rows


def counts(rows, votes):
    given = [r for r in rows if r["delivered"]]
    support = Counter(r["full"] for r in given)
    require(set(support) <= set("SNU"), "Missing grade")
    sensitivity = {x: dict(harm=sum(votes[r["card"]][x] == "N" for r in given),
                           benefit=sum(r["exact"] and votes[r["card"]][x] == "S" for r in given))
                   for x in ("a", "b")}
    return dict(n=len(rows), delivered=len(given), hit=sum(r["hit"] for r in rows),
                support={k: support[k] for k in "SNU"},
                statuses=Counter(r["status"] for r in rows),
                exact=sum(r["exact"] for r in given), accepted=sum(r["accepted"] for r in given),
                joint=sum(r["joint"] for r in given), benefit=sum(r["benefit"] for r in given),
                risk=ratio(support["N"], len(given)), sensitivity=sensitivity,
                length=sum(r["stop"] == "length" for r in rows))


def targets(baseline, combined, empty):
    return dict(harm=2*combined["support"]["N"] <= baseline["support"]["N"] > 0,
                retained=10*combined["benefit"] >= 9*baseline["benefit"] > 0,
                retrieved=100*combined["hit"] >= 85*400,
                empty=not any(r["delivered"] for r in empty))


def summarize(rows, votes, search, control_raw):
    main = [r for r in rows if r["kind"] == "main"]
    empty = [r for r in rows if r["kind"] == "empty"]
    require(len(main) == 2000 and len(empty) == 100, "Wrong panel count")
    stats = paired(main)
    require(stats["shifts"] == {"answer": 400, "null": 100}, "Bad strata")
    arms = {}
    for arm in ARMS:
        panel = [r for r in main if r["arm"] == arm]
        arms[arm] = dict(main=counts(panel, votes),
                         answer=counts([r for r in panel if r["group"] == "answer"], votes),
                         null=counts([r for r in panel if r["group"] == "null"], votes),
                         hit=counts([r for r in panel if r["hit"]], votes),
                         miss=counts([r for r in panel if not r["hit"] and r["group"] == "answer"], votes))
    controls = counts([r for r in empty if r["arm"] == "baseline"], votes)
    require(controls["n"] == 50 and not any(r["pid"] for r in empty), "Empty panel changed")
    raw_states = Counter()
    for row in empty:
        if row["arm"] != "baseline":
            continue
        raw = control_raw[row["uid"]]["raw"]
        tag = "bare_nulls" if raw.split() == ["null", "null"] else row["proposal"]
        raw_states[tag] += 1
    baseline, combined = [arms[a]["main"] for a in ("baseline", "combined")]
    goals = targets(baseline, combined, empty)
    runtime = {}
    for stage in STAGES:
        run = load(OUT / f"{stage}.json")
        blocks = run["blocks"]
        entries = [v for b in blocks for v in b["results"].values()]
        runtime[stage] = dict(calls=len(entries), batches=len(blocks),
                              tokens=sum(len(r["ids"]) for r in entries),
                              seconds=round(sum(b["elapsed_ms"] for b in blocks)/1000, 3),
                              peak_bytes=max(b["peak_bytes"] for b in blocks))
    return dict(selected=search["selected"], paired=stats, models=runtime, arms=arms,
                controls=controls, raw_empty=raw_states, goals=goals, passes=all(goals.values()),
                evidence=dict(n=len(votes), agreed=sum(r["a"] == r["b"] for r in votes.values()),
                              pairs=Counter(r["a"]+r["b"] for r in votes.values())))


def replay(write=False):
    dev, search = retrieval("dev"), retrieval("final")
    require(dev["selected"] == search["selected"], "Retrieval drift")
    inputs = [OUT / f"{stage}{ext}" for stage in STAGES for ext in (".json", "-lock.json")]
    inputs += [OUT / n for n in ("queries.json", "key.json", "index.json", "excluded.json",
                                "audit_a.tsv", "audit_b.tsv", "proposals.json")]
    inputs += [SEARCH / f"{s}{suffix}.json" for s in ("dev", "final")
               for suffix in ("", "-metrics", "-run", "-candidates", "-evidence")]
    manifest = {f.parent.name+"/"+f.name: digest(f.read_text()) for f in inputs}
    freeze(OUT / "manifest.json", manifest, write)
    questions = load(OUT / "queries.json")
    keys = load(OUT / "key.json")
    docs = load(SEARCH / "final-evidence.json")
    parsed, packet = proposals()
    freeze(OUT / "proposals.json", parsed)
    judged = archived("verify", packet)
    cards, links = cards_for(parsed, questions, docs)
    votes = readings(cards)
    rows = assess(parsed, keys, docs, links, votes, judged, search)
    raw = {k: v for b in load(OUT / "baseline.json")["blocks"] for k, v in b["results"].items()}
    metrics = summarize(rows, votes, search, raw)
    freeze(OUT / "decisions.json", rows, write)
    freeze(OUT / "metrics.json", metrics, write)
    print(len(rows), "decisions,", len(cards), "unique cards,", fingerprint(metrics))
    for a in ARMS:
        m = metrics["arms"][a]["main"]
        print(a, m["delivered"], m["support"], m["benefit"], m["joint"])
    print(metrics["goals"], "primary p", metrics["paired"]["exact_p"])
    return rows, metrics


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--write", action="store_true")
    replay(p.parse_args().write)
