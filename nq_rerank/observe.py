"""Freeze candidate scores and sentence logits without opening evaluation keys."""
import argparse
from importlib.metadata import version
from pathlib import Path
import platform
from time import perf_counter

from nq_200 import load, require, freeze
from nq_final import SEARCH
from nq_inpage import OUT as PREVIOUS
from nq_inpage.protocol import CHUNK, compact, source
from nq_inpage.retrieve import corpus, score_pairs
from nq_search import sha
from nq_search.encode import prepare, encode
from nq_search.rank import dense, embeddings
from nq_search.replay import PROTOCOL, RERANK, ordered
from nq_sentence.bounds import spans

from . import OUT, PANELS


def questions(panel):
    require(panel in PANELS, "Unknown panel")
    if panel != "reserve":
        return source(panel)[1]
    require(sha(OUT / "queries.json") == load(OUT / "index.json")["queries_sha256"],
            "New questions changed")
    return load(OUT / "queries.json")


def pool(panel):
    if panel == "reserve":
        rows = load(OUT / "reserve-pool.json")
    else:
        path = PREVIOUS / f"{panel}-observations.json"
        require(sha(path) == load(PREVIOUS / f"{panel}-run.json")["binding"]["observations"],
                "Changed 3.1 candidates")
        rows = {}
        for k, row in load(path).items():
            first = row["dense"][:RERANK]
            rows[k] = {"dense": first, "ce": {p: row["ce"][p] for p, _ in first}}
    for r in rows.values():
        require(set(r) == {"dense", "ce"} and
                set(ordered(r["dense"], RERANK)) == r["ce"].keys(), "Invalid candidate pool")
    return rows


def reserve_pool(root, docs, queries, timing, write):
    folder = root / "search/final"
    rec = load(folder / "encoding.json")
    original = load(SEARCH / "final-run.json")
    require(rec["inputs"] == original["inputs"] and
            rec["paragraphs"]["sha256"] == original["embeddings_sha256"]["paragraphs"],
            "Unexpected v2 vectors")
    ids = sorted(docs)
    matrix = embeddings(folder, "paragraphs", rec, len(ids))
    start = perf_counter()
    vectors, trunc = encode([queries[k] for k in sorted(queries)], "dense")
    require(trunc == 0, "Truncated question")
    records = {k: {"dense": dense(ids, matrix, v)[:RERANK], "ce": {}}
               for k, v in zip(sorted(queries), vectors, strict=True)}
    timing["dense_s"] = round(perf_counter() - start, 3)
    pairs = sorted((k, p) for k, r in records.items() for p, _ in r["dense"])
    timing["baseline"] = score_pairs(pairs, records, queries, docs)
    require(timing["baseline"]["truncated"] == 0, "Truncated paragraph")
    compact(OUT / "reserve-pool.json", records, write)


def sentences(queries, records, docs, timing):
    require(queries.keys() == records.keys(), "Wrong question set")
    start = perf_counter()
    values, batch, slots = {}, [], []
    reused = total = 0

    def flush():
        logits, trunc = encode(batch, "ce")
        require(trunc == 0, "Truncated sentence")
        for (k, p), value in zip(slots, logits, strict=True):
            values[k][p].append(float(value))
        batch.clear()
        slots.clear()

    for k in sorted(records):
        values[k] = {}
        for p, logit in sorted(records[k]["ce"].items()):
            doc = docs[p]
            body = doc["body"]
            parts = spans(body)
            total += len(parts)
            if len(parts) == 1:
                require(parts == [[0, len(body)]], "Cannot reuse incomplete span")
                values[k][p] = [logit]
                reused += 1
                continue
            values[k][p] = []
            for a, b in parts:
                batch.append((queries[k], doc["title"] + "\n" + body[a:b]))
                slots.append((k, p))
                if len(batch) == CHUNK:
                    flush()
    if batch:
        flush()
    timing.update(sentence_s=round(perf_counter() - start, 3),
                  pairs=total-reused, reused=reused)
    return values


def observe(panel, root, write):
    prepare()
    queries = questions(panel)
    docs = corpus("fresh" if panel == "fresh" else "old", root)
    timing = {}
    if panel == "reserve":
        reserve_pool(root, docs, queries, timing, write)
    records = pool(panel)
    values = sentences(queries, records, docs, timing)
    compact(OUT / f"{panel}-sentences.json", values, write)
    record = OUT / f"{panel}-run.json"
    if write and not record.exists():
        runtime = {k: version(k) for k in ("numpy", "onnxruntime", "tokenizers")}
        runtime.update(python=platform.python_version(), machine=platform.machine(),
                       system=platform.system())
        freeze(record, dict(timing=timing, runtime=runtime, chunk=CHUNK,
                            protocol=PROTOCOL, panel=panel), True)
    saved = load(record)
    require(saved["protocol"] == PROTOCOL and saved["chunk"] == CHUNK and saved["panel"] == panel
            and all(saved["timing"][k] == timing[k] for k in ("pairs", "reused")),
            "Observation protocol drift")
    print(panel, timing, flush=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("panel", choices=PANELS)
    parser.add_argument("--v2", type=Path, required=True)
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    observe(args.panel, args.v2.resolve(), args.write)
