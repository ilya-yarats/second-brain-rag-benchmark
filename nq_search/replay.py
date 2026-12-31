"""Rebuild six top fives from saved candidate scores. Standard library only."""
import argparse
import math
import re
from collections import Counter

from nq_200 import freeze, load, require
from search import ranked

from . import OUT, SOURCE, sha
from .encode import ASSETS, BATCH, LENGTH, REVISIONS, THREADS

FIRST = ("bm25", "dense", "hybrid")
POOL, RRF_K, RERANK, TOP = 100, 60, 20, 5
STAGES = ("bm25_index", "bm25_search", "dense_index", "dense_queries", "dense_search",
          "hybrid_search", "ce_joint")
PROTOCOL = dict(revisions={k: list(v) for k, v in REVISIONS.items()},
                assets={k: dict(bytes=v[0], sha256=v[1]) for k, v in ASSETS.items()},
                lengths=LENGTH, batch=BATCH, threads=THREADS, pool=POOL, rrf_k=RRF_K,
                rerank=RERANK, top=TOP, tie="ascending_pid", provider="CPUExecutionProvider",
                passage="title + LF + body", dense="masked mean then L2 and inner product",
                ce="question then passage, truncate only passage, raw logit")


def fusion(row):
    scores = Counter()
    for name in ("bm25", "dense"):
        for rank, (pid, _) in enumerate(row[name], 1):
            scores[pid] += 1 / (RRF_K + rank)
    return [[pid, scores[pid]] for pid in ranked(scores)[:RERANK]]


def pool(row):
    return {pid for name in FIRST for pid, _ in row[name][:RERANK]}


def ordered(pairs, size):
    require(len(pairs) == size, "Bad candidate count")
    for pid, score in pairs:
        require(re.fullmatch("[a-f0-9]{20}", pid) and type(score) in (float, int)
                and math.isfinite(score), "Invalid candidate or score")
    scores = dict(pairs)
    require(len(scores) == size and list(scores) == ranked(scores), "Bad order or duplicate PID")
    return list(scores)


def rankings(records):
    result = {name + suffix: {} for suffix in ("", "_ce") for name in FIRST}
    for key, row in records.items():
        require(set(row) == {*FIRST, "ce"}, "Candidate fields drift")
        require(row["hybrid"] == fusion(row), "Incorrect hybrid scores")
        union = pool(row)
        ce = ordered(row["ce"], len(union))
        require(set(ce) == union, "Wrong cross-encoder pool")
        for name in FIRST:
            ranking = ordered(row[name], RERANK if name == "hybrid" else POOL)
            selection = set(ranking[:RERANK])
            result[name][key] = ranking[:TOP]
            result[name + "_ce"][key] = [p for p in ce if p in selection][:TOP]
    return result


def check_baseline(split, output):
    if split == "dev":
        baseline = SOURCE[split] / "ranking.json"
        require(sha(baseline) == load(SOURCE[split] / "index.json")["ranking_sha256"],
                "Historical rankings drift")
        require(output["bm25"] == load(baseline), "Study 4 BM25 mismatch")


def replay(split):
    source = SOURCE[split]
    meta = load(source / "index.json")
    queries = load(source / "queries.json")
    run = load(OUT / f"{split}-run.json")
    path = OUT / f"{split}-candidates.json"
    require(run["protocol"] == PROTOCOL, "Search protocol drift")
    require(run["inputs"] == {k: meta[k + "_sha256"] for k in ("corpus", "queries")}
            and sha(source / "queries.json") == run["inputs"]["queries"], "Search inputs drift")
    require(run["candidates_sha256"] == sha(path) and
            run["rankings_sha256"] == sha(OUT / f"{split}.json"), "Search observations drift")
    records = load(path)
    require(records.keys() == queries.keys() and run["queries"] == len(queries)
            and run["paragraphs"] == meta["paragraphs"], "Wrong search cohort")
    output = rankings(records)
    require(run["ce_pairs"] == sum(len(r["ce"]) for r in records.values()) and
            run["ce_requests"] == len(queries) * RERANK * len(FIRST), "Wrong CE work count")
    require(set(run["seconds"]) == set(STAGES) and
            all(math.isfinite(s) and s >= 0 for s in run["seconds"].values()), "Bad timing")
    check_baseline(split, output)
    freeze(OUT / f"{split}.json", output)
    return output


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=SOURCE)
    args = parser.parse_args()
    result = replay(args.split)
    print(f"{args.split}: {len(result)} methods × {len(result['bm25'])} queries verified")
