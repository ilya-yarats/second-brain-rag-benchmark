"""Frozen question-only retrieval. No scoring key needed."""
import argparse

from nq_pilot import contains
from search import Index
from . import CACHE, OUT, fingerprint, freeze, load, require


def shared_index(corpus):
    return Index({pid: dict(title=p["title"], body=p["body"], links=[])
                  for pid, p in corpus.items()})


def retrieve(queries, corpus):
    index = shared_index(corpus)
    lists, passages = {}, {}
    for i, (key, q) in enumerate(sorted(queries.items()), 1):
        top = index.bm25(q)[:5]
        require(len(set(top)) == 5, "Incomplete result")
        lists[key] = top
        for pid in top:
            passages[pid] = corpus[pid]
        if i % 50 == 0:
            print(f"Retrieved {i}", flush=True)
    return {"ranking.json": lists, "passages.json": passages}


def check_inputs():
    meta = load("index.json")
    queries, corpus = load("queries.json"), load(CACHE / "corpus.json")
    require(fingerprint(queries) == meta["queries_sha256"], "Changed queries")
    require(fingerprint(corpus) == meta["corpus_sha256"], "Changed corpus")
    return queries, corpus


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    questions, docs = check_inputs()
    data = retrieve(questions, docs)
    for name, value in data.items():
        freeze(OUT / name, value, args.write)
    print("Full question echoes in top five", sum(
        any(contains(docs[p]["body"], q) for p in data["ranking.json"][k])
        for k, q in questions.items()))
