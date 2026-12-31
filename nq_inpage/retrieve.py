"""Offline inference. Read only passages, queries, frozen scores and asset hashes."""
import argparse
from importlib.metadata import version
from pathlib import Path
from time import perf_counter
import platform

from nq_200 import freeze, load, require
from nq_final import SEARCH
from nq_search import sha
from nq_search.encode import encode, passage, prepare
from nq_search.rank import embeddings
from nq_search.replay import RERANK
from search import Index
from . import CACHE, OUT
from .protocol import (CHUNK, PANELS, bindings, catalog_entry, compact, historical, initial,
                       pages, rankings, source)


def corpus(panel, root):
    meta, _ = source("old")
    raw = root / "corpus.json"
    require(sha(raw) == meta["corpus_sha256"], "Wrong background index")
    docs = load(raw)
    if panel == "fresh":
        current, _ = source(panel)
        extra = CACHE / "new.json"
        require(sha(extra) == current["corpus_sha256"], "Wrong new passages")
        adds = load(extra)
        require(docs.keys().isdisjoint(adds), "Overlapping bodies")
        docs.update(adds)
    return docs


def lexical(q, docs, pids):
    index = Index({p: dict(title="", body=docs[p]["body"], links=[]) for p in sorted(pids)})
    return index.bm25(q)


def vectors(panel, root, docs, questions, timing):
    import numpy as np
    folder = root / "search/final"
    run = load(folder / "encoding.json")
    pinned = load(SEARCH / "final-run.json")
    require(run["inputs"] == pinned["inputs"] and
            all(run[k]["sha256"] == h for k, h in pinned["embeddings_sha256"].items()),
            "Wrong background vectors")
    matrix = embeddings(folder, "paragraphs", run, pinned["paragraphs"])
    if panel == "old":
        return sorted(docs), matrix, embeddings(folder, "queries", run, len(questions))
    start = perf_counter()
    new = sorted(load(CACHE / "new.json"))
    added, trunc_p = encode([passage(docs[p]) for p in new], "dense")
    queries, trunc_q = encode([questions[k] for k in sorted(questions)], "dense")
    timing.update(encode_s=round(perf_counter()-start, 3), trunc_body=trunc_p, trunc_q=trunc_q)
    ids = sorted(docs.keys()-set(new)) + new
    require(len(ids) == len(docs) == len(matrix)+len(new), "Wrong dense index size")
    order = np.argsort(ids)
    return sorted(docs), np.concatenate((matrix, added))[order], queries


def score_pairs(pairs, rows, queries, docs):
    """Stable ordering within bounded CPU chunks. A query/passage is scored once."""
    require(pairs == sorted(set(pairs)), "Duplicate or unsorted pairs")
    start, truncated = perf_counter(), 0
    for i in range(0, len(pairs), CHUNK):
        group = pairs[i:i+CHUNK]
        logits, trunc = encode([(queries[k], passage(docs[p])) for k, p in group], "ce")
        truncated += trunc
        for (k, p), score in zip(group, logits, strict=True):
            require(p not in rows[k]["ce"], "Repeated cross-encoding")
            rows[k]["ce"][p] = float(score)
        print("Scored", i+len(group), "/", len(pairs), flush=True)
    return dict(seconds=round(perf_counter()-start, 3), pairs=len(pairs), truncated=truncated)


def collect(panel, root, write):
    import numpy as np
    prepare()
    _, questions = source(panel)
    docs = corpus(panel, root)
    catalog = {p: catalog_entry(p, d) for p, d in docs.items()}
    grouped = pages(catalog)
    new = catalog if panel == "old" else {p: catalog[p] for p in load(CACHE / "new.json")}
    compact(OUT / f"{panel}-catalog.json", new, write)
    timing = {}
    ids, matrix, vec = vectors(panel, root, docs, questions, timing)
    previous, original = historical() if panel == "old" else ({}, {})
    rows = {k: {"ce": {}} for k in sorted(questions)}
    start = perf_counter()
    # Keep the complete cosine order in memory only until the matched K is known.
    cosine = {}
    for k, query in zip(rows, vec, strict=True):
        scores = matrix @ query
        order = np.argsort(-scores, kind="stable")
        cosine[k] = (order, scores)
        if previous:
            require(previous[k]["dense"] == [[ids[j], float(scores[j])] for j in order[:100]],
                    "Historical dense scores drifted")
            ce = dict(previous[k]["ce"])
            rows[k]["ce"] = {ids[j]: ce[ids[j]] for j in order[:RERANK]}
    timing["cosine_s"] = round(perf_counter()-start, 3)
    if not previous:
        pairs = sorted((k, ids[j]) for k, (order, _) in cosine.items() for j in order[:RERANK])
        timing["baseline"] = score_pairs(pairs, rows, questions, docs)
    start = perf_counter()
    extra_pairs = []
    for k, row in rows.items():
        order, scores = cosine.pop(k)
        first = [ids[j] for j in order[:RERANK]]
        base, local = initial(first, row["ce"], catalog, grouped)
        if original:
            require(base == original[k], "Baseline changed")
        size = RERANK + len(local.difference(first))
        row["dense"] = [[ids[j], float(scores[j])] for j in order[:size]]
        row["lexical"] = lexical(questions[k], docs, local)
        extras = (local | {p for p, _ in row["dense"]}).difference(first)
        extra_pairs.extend((k, p) for p in sorted(extras))
    timing["expand_and_bm25_s"] = round(perf_counter()-start, 3)
    timing["extra"] = score_pairs(extra_pairs, rows, questions, docs)
    for row in rows.values():
        rankings(row, catalog, grouped)
    compact(OUT / f"{panel}-observations.json", rows, write)
    record = OUT / f"{panel}-run.json"
    binding = bindings(panel)
    if write and not record.exists():
        runtime = {k: version(k) for k in ("numpy", "onnxruntime", "tokenizers")}
        runtime.update(system=platform.system(), machine=platform.machine(), python=platform.python_version())
        freeze(record, dict(binding=binding, timing=timing, runtime=runtime), True)
    require(load(record)["binding"] == binding, "Run record drift")
    print(panel, timing)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=PANELS)
    parser.add_argument("--v2", type=Path, required=True, help="Reconstructed v2 working cache")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    collect(args.panel, args.v2.resolve(), args.write)
