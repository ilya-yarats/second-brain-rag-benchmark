"""Seal and replay the two generation stages and the shared blind verifier."""
import argparse
import json
import os
from pathlib import Path

from nq_200 import fingerprint, freeze, load, require
from nq_generation.prompts import parse
from nq_pilot.verify import messages
from nq_quote.infer import execute
from nq_quote.protocol import BATCH, development, insert, request
from nq_quote.replay import check_tokens, validate_run
from . import CACHE, OUT, SEARCH

STAGES = {"baseline": "g3-7b", "alternative": "g3-7b", "verify": "reader3"}


def generation(questions, ranks, docs, empty=()):
    """Keys and ordinal display positions are local bookkeeping only."""
    jobs, mapping = {}, {}
    require(set(ranks) == set(questions), "Missing search question")
    for k in sorted(questions):
        require(len(set(ranks[k])) == len(ranks[k]) == 5, "Top-five panel changed")
        for kind in (("main", "empty") if k in empty else ("main",)):
            panel = list(enumerate(ranks[k], 1)) if kind == "main" else []
            msg = request(questions[k], docs, panel, "7b", "base", kind == "empty")
            mapping[kind+"/"+k] = dict(uid=insert(jobs, msg), sources=[pid for _, pid in panel])
    return jobs, mapping


def question_inputs():
    queries, key = load(OUT / "queries.json"), load(OUT / "key.json")
    meta = load(OUT / "index.json")
    require(fingerprint(queries) == meta["queries_sha256"] and fingerprint(key) == meta["key_sha256"]
            and len(queries) == 500 and queries.keys() == key.keys(), "Cohort drift")
    controls = sorted(k for k, ref in key.items() if ref["group"] == "answer")[:50]
    require(len(controls) == 50, "Control coverage")
    return queries, controls


def baseline():
    q, controls = question_inputs()
    if (SEARCH / "final-evidence.json").exists():
        docs = load(SEARCH / "final-evidence.json")
        ranks = load(SEARCH / "final.json")["bm25"]
    else:
        # Label-free BM25 can be prepared while the dense index is being built.
        docs = load(CACHE / "first-passages.json")
        ranks = load(CACHE / "first-ranking.json")
    return generation(q, ranks, docs, controls)


def prepare_early():
    from nq_200.retrieve import retrieve
    q, _ = question_inputs()
    corpus = load(CACHE / "corpus.json")
    require(fingerprint(corpus) == load(OUT / "index.json")["corpus_sha256"], "Index drift")
    for name, data in retrieve(q, corpus).items():
        freeze(CACHE / ("first-"+name), data, True)


def comparison():
    selected = load(SEARCH / "dev-metrics.json")["selected"]
    q, controls = question_inputs()
    docs = load(SEARCH / "final-evidence.json")
    ranks = load(SEARCH / "final.json")
    ordinary = generation(q, ranks["bm25"], docs, controls)
    jobs, mapping = generation(q, ranks[selected], docs)
    for uid in ordinary[0].keys() & jobs.keys():
        require(jobs.pop(uid) == ordinary[0][uid], "Message collision")
    return ordinary, (jobs, mapping)


def lock_for(stage, jobs, links):
    return dict(model=STAGES[stage], batch=BATCH, limit=5 if stage == "verify" else 128,
                inputs=fingerprint(jobs), mapping=fingerprint(links),
                calls=len(jobs), assignments=len(links))


def archived(stage, packet, partial=False):
    jobs, links = packet
    path = OUT / f"{stage}.json"
    if partial and not path.exists():
        log = CACHE / "runs" / f"{stage}.jsonl"
        if not log.exists():
            return {}
        records = log.read_bytes().split(b"\n")[:-1]
        if not records:
            return {}
        data = dict(config=json.loads(records[0]), blocks=list(map(json.loads, records[1:])))
    else:
        data = load(path)
        partial = False
    lock = lock_for(stage, jobs, links)
    freeze(OUT / f"{stage}-lock.json", lock)
    return validate_run(stage, jobs, lock, data["config"], data["blocks"], partial)


def proposals(partial=False, early=False):
    q, _ = question_inputs()
    docs = load(CACHE / "first-passages.json") if early else load(SEARCH / "final-evidence.json")
    packets = (baseline(),) if early else comparison()
    generated, parsed, judges, links = {}, {}, {}, {}
    for stage, packet in zip(("baseline", "alternative"), packets):
        raw = archived(stage, packet, partial)
        require(not generated.keys() & raw.keys(), "Repeated inference")
        generated.update(raw)
        for item, row in sorted(packet[1].items()):
            uid = row["uid"]
            if uid not in generated:
                require(partial, "No response")
                continue
            k = item.split("/")[1]
            visible = dict(enumerate(row["sources"], 1))
            reply = generated[uid]
            state, answer, number = parse(reply["raw"], "json", visible)
            pid = visible.get(number)
            name = stage+"/"+item
            record = parsed[name] = dict(uid=uid, answer=answer, source=number, pid=pid,
                                         state=state, stop=reply["stop"], judge=None)
            if state == "answer":
                doc = docs[pid]
                card = dict(question=q[k], answer=answer, title=doc["title"])
                record["judge"] = links[name] = insert(judges, messages(card, doc["body"]))
    return parsed, (judges, links)


def prepare(stage, packet):
    jobs, links = packet
    lock = lock_for(stage, jobs, links)
    warm = development("verify7" if stage == "verify" else "gen7")
    freeze(OUT / f"{stage}-lock.json", lock, True)
    freeze(CACHE / f"{stage}.json", dict(lock=lock, warm=warm, jobs=jobs), True)
    print(stage, lock["calls"], "distinct requests", lock["inputs"])


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=STAGES)
    ap.add_argument("action", choices=("prepare", "infer", "archive", "tokens", "early"))
    ap.add_argument("--models", type=Path)
    ap.add_argument("--out", type=Path, default=CACHE / "runs")
    args = ap.parse_args()
    stage = args.stage
    if args.action in ("tokens", "infer") and not args.models:
        ap.error("--models required")
    if args.action == "early":
        require(stage == "baseline", "Only BM25 may be prepared early")
        prepare_early()
        return
    if args.action == "infer":
        lock = load(CACHE / f"{stage}.json")["lock"]
        freeze(OUT / f"{stage}-lock.json", lock)
        execute(stage, args.models.resolve(), CACHE, args.out.resolve())
        return
    if stage == "baseline":
        packet = baseline()
    elif stage == "alternative":
        packet = comparison()[1]
    else:
        parsed, packet = proposals()
        freeze(OUT / "proposals.json", parsed, args.action == "prepare")
    if args.action == "prepare":
        prepare(stage, packet)
        return
    if args.action == "archive":
        data = load(args.out.resolve() / f"{stage}.json")
        lock = lock_for(stage, *packet)
        freeze(OUT / f"{stage}-lock.json", lock)
        validate_run(stage, packet[0], lock, data["config"], data["blocks"])
        freeze(OUT / f"{stage}.json", data, True)
    replies = archived(stage, packet)
    if args.action == "tokens":
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          TOKENIZERS_PARALLELISM="false")
        check_tokens(args.models.resolve(), STAGES[stage], stage, packet[0], replies)
    print(stage, len(replies), "checked")


if __name__ == "__main__":
    main()
