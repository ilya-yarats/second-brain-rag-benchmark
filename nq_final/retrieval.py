"""Rebuild six rank lists, then score reference identity separately from support."""
import argparse
import random
from pathlib import Path

from nq_200 import fingerprint, freeze, load, require
from nq_200.score import location
from nq_generation.paired import _interval
from nq_pilot import digest, contains
from nq_search.replay import replay as reconstruction
from . import DEV, METHODS, OUT, SEARCH


def select(scores):
    """Highest top-five count, then first hits, then the locked method order."""
    return max(METHODS[1:], key=lambda a: (scores[a]["hits"], scores[a]["first"]))


def position(pids, docs, key):
    return next((i for i, p in enumerate(pids, 1) if location(docs[p], key)), None)


def paired(pairs, reference):
    keys = sorted(k for k, r in reference.items() if r["answer"])
    columns = {m: [int(bool(pairs[m][k])) for k in keys] for m in METHODS}
    blocks = [[tuple(columns[m][i] for m in METHODS) for i, k in enumerate(keys)
               if reference[k]["group"] == group]
              for group in sorted({reference[k]["group"] for k in keys})]
    rng = random.Random(0)
    samples = [tuple(map(sum, columns.values()))]
    for _ in range(10000):
        draw = [row for block in blocks for row in rng.choices(block, k=len(block))]
        samples.append(tuple(map(sum, zip(*draw))))
    result = {}
    for j, m in enumerate(METHODS):
        ranks = [pairs[m][k] for k in keys]
        added = [k for k in keys if pairs[m][k] and not pairs["bm25"][k]]
        lost = [k for k in keys if not pairs[m][k] and pairs["bm25"][k]]
        result[m] = dict(n=len(keys), first=ranks.count(1), hits=sum(columns[m]),
                         mrr5=sum(1/x for x in ranks if x)/len(keys),
                         recall=_interval([s[j] for s in samples]),
                         delta=_interval([s[j]-s[0] for s in samples]),
                         added=added, lost=lost)
    return result


def evaluate(split, corpus=None, write=False):
    source = DEV if split == "dev" else OUT
    meta = load(source / "index.json")
    queries, key = (load(source / f"{name}.json") for name in ("queries", "key"))
    require(fingerprint(queries) == meta["queries_sha256"] and
            fingerprint(key) == meta["key_sha256"] and key.keys() == queries.keys(),
            "Wrong queries or key")
    ranks = reconstruction(split)
    require(set(ranks) == set(METHODS) and all(r.keys() == queries.keys() for r in ranks.values()),
            "Panel mismatch")
    pids = {pid for variant in ranks.values() for group in variant.values() for pid in group}
    path = SEARCH / f"{split}-evidence.json"
    if corpus:
        docs = load(corpus.resolve())
        require(fingerprint(docs) == meta["corpus_sha256"], "Full index hash")
        freeze(path, {p: docs[p] for p in pids}, write)
    docs = load(path)
    require(docs.keys() == pids, "Incomplete evidence subset")
    for pid, d in docs.items():
        require(digest(d["body"])[:20] == pid and d["title"] == d["locators"][0]["title"],
                "Changed paragraph")
        for loc in d["locators"]:
            start, end = loc["tokens"]
            require(loc["candidate"] >= 0 and 0 <= start < end and
                    loc["url"].startswith("https://en.wikipedia.org/") and
                    loc["url"].split("oldid=")[-1].isdigit(), "Invalid locator")
    positions, echoes = {}, {}
    for method in METHODS:
        positions[method] = {k: position(ids, docs, key[k]) for k, ids in ranks[method].items()}
        echoes[method] = sorted(k for k, ids in ranks[method].items() if any(
            contains(docs[p]["body"], queries[k]) for p in ids))
    scores = paired(positions, key)
    if split == "dev":
        require(scores["bm25"]["hits"] == 112 and scores["bm25"]["first"] == 59 and
                ranks["bm25"] == load(DEV / "ranking.json"), "Baseline replication failure")
        selected = select(scores)
    else:
        selected = load(SEARCH / "dev-metrics.json")["selected"]
    result = dict(selected=selected, methods=scores, echoes=echoes, positions=positions,
                  evidence_sha256=fingerprint(docs), index_sha256=fingerprint(meta),
                  rankings_sha256=fingerprint(ranks), run_sha256=fingerprint(load(SEARCH / f"{split}-run.json")))
    freeze(SEARCH / f"{split}-metrics.json", result, write)
    print(split, "choice", selected, "evidence", len(docs))
    for m, r in scores.items():
        print(m, r["first"], r["hits"], round(r["mrr5"], 4),
              "+", len(r["added"]), "-", len(r["lost"]), r["delta"]["ci"])
    return result


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("split", choices=("dev", "final"))
    p.add_argument("--corpus", type=Path)
    p.add_argument("--write", action="store_true")
    args = p.parse_args()
    evaluate(args.split, args.corpus, args.write)
