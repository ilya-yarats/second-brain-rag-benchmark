"""Exhaustively rank the full corpus, fuse first stages and cross-encode their union."""
import argparse
import json
import platform
from importlib.metadata import version
from time import perf_counter

from nq_200 import freeze, load, require
from nq_200.retrieve import shared_index
from search import term_sum, words

from . import CACHE, OUT, SOURCE, inputs, sha
from .encode import encode, passage, prepare
from .replay import (FIRST, POOL, PROTOCOL, RERANK, check_baseline, fusion,
                     pool, rankings, replay)


def lexical(index, query):
    # Index.bm25 returns IDs only. Reconstruct the scores of the returned
    # candidates using the identical term order and constants from search.py.
    terms = words(query)
    k1, b = 1.2, 0.75
    rows = []
    for pid in index.bm25(query)[:POOL]:
        tf = index.tf[pid]
        norm = k1 * (1 - b + b * index.lengths[pid] / index.avg)
        score = term_sum(index.idf[t] * tf[t] * (1 + k1) / (tf[t] + norm)
                         for t in terms if tf[t])
        rows.append([pid, score])
    return rows


def dense(pids, matrix, vector):
    import numpy as np
    scores = matrix @ vector
    # Input PIDs are in ascending order. Preserve that order at exact ties.
    order = np.argsort(-scores, kind="stable")[:POOL]
    return [[pids[i], float(scores[i])] for i in order]


def embeddings(folder, name, run, size):
    import numpy as np
    path = folder / f"{name}.npy"
    require(sha(path) == run[name]["sha256"], "Embedding drift")
    matrix = np.load(path, allow_pickle=False)
    require(matrix.shape == (size, 384) and np.isfinite(matrix).all(), "Invalid embeddings")
    return matrix


def retrieve(split, corpus, queries, hashes):
    folder = CACHE / split
    run = load(folder / "encoding.json")
    require(run["inputs"] == hashes, "Different inputs used for encoding")
    pids, keys = sorted(corpus), sorted(queries)
    matrix = embeddings(folder, "paragraphs", run, len(pids))
    vectors = embeddings(folder, "queries", run, len(keys))
    seconds = dict(dense_index=run["paragraphs"]["seconds"], dense_queries=run["queries"]["seconds"])

    start = perf_counter()
    index = shared_index(corpus)
    seconds["bm25_index"] = round(perf_counter() - start, 3)
    start = perf_counter()
    records = {k: dict(bm25=lexical(index, queries[k])) for k in keys}
    seconds["bm25_search"] = round(perf_counter() - start, 3)
    del index
    print("BM25 complete", seconds, flush=True)

    start = perf_counter()
    for k, vector in zip(keys, vectors, strict=True):
        records[k]["dense"] = dense(pids, matrix, vector)
    seconds["dense_search"] = round(perf_counter() - start, 3)
    start = perf_counter()
    for row in records.values():
        row["hybrid"] = fusion(row)
    seconds["hybrid_search"] = round(perf_counter() - start, 3)

    start = perf_counter()
    pairs = [(k, p) for k in keys for p in sorted(pool(records[k]))]
    texts = [(queries[k], passage(corpus[p])) for k, p in pairs]
    logits, truncated = encode(texts, "ce")
    for (k, p), score in zip(pairs, logits, strict=True):
        records[k].setdefault("ce", []).append([p, float(score)])
    for row in records.values():
        row["ce"].sort(key=lambda item: (-item[1], item[0]))
    seconds["ce_joint"] = round(perf_counter() - start, 3)

    runtime = {k: version(k) for k in ("numpy", "tokenizers", "onnxruntime")}
    runtime.update(python=platform.python_version(), architecture=platform.machine(),
                   system=platform.system())
    report = dict(inputs=hashes, queries=len(queries), paragraphs=len(corpus),
                  ce_pairs=len(pairs), ce_requests=len(keys) * len(FIRST) * RERANK,
                  protocol=PROTOCOL, runtime=runtime, seconds=seconds,
                  truncated=dict(ce=truncated, paragraphs=run["paragraphs"]["truncated"],
                                 queries=run["queries"]["truncated"]),
                  embeddings_sha256={k: run[k]["sha256"] for k in ("paragraphs", "queries")})
    return records, report


def store(split, records, report, write):
    output = rankings(records)
    check_baseline(split, output)
    early = CACHE.parent / "first-ranking.json"
    if split == "final" and early.is_file():
        require(output["bm25"] == load(early), "Early transfer BM25 mismatch")
    candidates = OUT / f"{split}-candidates.json"
    target = OUT / f"{split}.json"
    if write and not candidates.exists():
        OUT.mkdir(parents=True, exist_ok=True)
        with candidates.open("x", encoding="utf8") as stream:
            # One question per line, preserving all score precision.
            stream.write("{\n")
            for i, (key, row) in enumerate(sorted(records.items())):
                if i:
                    stream.write(",\n")
                stream.write(json.dumps(key) + ":" + json.dumps(row, separators=(",", ":"),
                                                               allow_nan=False))
            stream.write("\n}\n")
    require(load(candidates) == records, "Candidate IDs, order or scores changed")
    freeze(target, output, write)
    report.update(candidates_sha256=sha(candidates), rankings_sha256=sha(target))
    path = OUT / f"{split}-run.json"
    if write and not path.exists():
        freeze(path, report, write=True)
    saved = load(path)
    for key in ("inputs", "embeddings_sha256", "protocol", "truncated", "ce_pairs", "ce_requests"):
        require(saved[key] == report[key], f"Rebuild differs in {key}")
    replay(split)
    print("Verified", split, report["seconds"], flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=SOURCE)
    parser.add_argument("corpus")
    parser.add_argument("--write", action="store_true", help="Freeze missing rankings and scores")
    args = parser.parse_args()
    prepare()
    data = inputs(args.split, args.corpus)
    observations, metadata = retrieve(args.split, *data)
    store(args.split, observations, metadata, args.write)
