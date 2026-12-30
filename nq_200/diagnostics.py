"""Read-only accounting of where proposals were lost, after primary scoring."""
from collections import Counter
import argparse

from . import OUT, freeze, load, norm
from .format_check import summarize


def diagnostic():
    ranks, docs, refs = (load(f"{k}.json") for k in ("ranking", "passages", "key"))
    rows = load("pairs.json")
    groups = {}
    for name, subset in {
        "reference": [k for k, r in rows.items() if r["group"] != "null"],
        "clear": [k for k, r in rows.items() if r["group"] == "clear"],
        "lower": [k for k, r in rows.items() if r["group"] == "lower"],
    }.items():
        found = [k for k in subset if rows[k]["reference_rank"]]
        groups[name] = dict(
            top1=Counter(rows[k]["ordinary"] for k in found if rows[k]["reference_rank"] == 1),
            top5=Counter(rows[k]["ordinary"] for k in found),
            missed=Counter(rows[k]["ordinary"] for k in subset if k not in found))
    first = [k for k in rows if rows[k]["reference_rank"] and rows[k]["ordinary"] == "abstained"]
    echoes = [k for k in first if " " + norm(refs[k]["answer"]) + " " in
              " " + norm(docs[ranks[k][rows[k]["reference_rank"] - 1]]["body"]) + " "]
    alternate = summarize()["prefix"]
    return dict(retrieval=groups, refusal_with_reference=len(first),
                refusal_with_literal_answer=len(echoes),
                prefix=dict(n=len(alternate),
                            exact=sum(bool(r["exact"]) for r in alternate.values()),
                            exact_supported=sum(r["audit"] == "S" and r["exact"] is True
                                                for r in alternate.values()),
                            agreement=sum(r["a"] == r["b"] for r in alternate.values()),
                            approvals=Counter(r["audit"] for r in alternate.values()
                                              if r["verdict"] == "S")),
                generation_ms=round(sum(r["generation_ms"] for r in rows.values()), 3),
                verification_ms=round(sum(r["evidence"]["ms"] for r in rows.values()
                                          if r["evidence"]), 3))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    freeze(OUT / "diagnostics.json", diagnostic(), args.write)
