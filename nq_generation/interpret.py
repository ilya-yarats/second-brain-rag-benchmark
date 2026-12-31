"""Separate descriptive review of empty-context behavior and answer variants."""
import argparse
import csv
from collections import Counter, defaultdict

from nq_200 import load, freeze, require, fingerprint
from . import OUT, CACHE
from .audit import proposals
from .score import evidence_rows, votes


def panels():
    cards, hits, decisions = proposals()
    rows = list(evidence_rows(hits, decisions, votes(cards)))
    output = {name: {} for name in ("empty", "variants")}
    codes = defaultdict(dict)
    refs, q = load(OUT / "key.json"), load(OUT / "queries.json")
    texts = {name: {uid: obs["raw"] for b in load(OUT / f"{name}.json")["blocks"]
                    for uid, obs in b["results"].items()}
             for name in ("reader", "reader3", "g3-smol", "g3-7b")}
    for r in rows:
        k = r["k"]
        if r["kind"] == "empty":
            name = "empty"
            card = dict(question=q[k], output=texts[r["stage"]][r["uid"]])
        elif (r["kind"] == "main" and r["label"] == "S" and
              r["group"] != "null" and not r["exact"]):
            name = "variants"
            card = dict(question=q[k], output=r["candidate"], reference=refs[k]["answer"])
        else:
            continue
        code = fingerprint(card)[:12]
        require(output[name].setdefault(code, card) == card, "Interpretation collision")
        arm = r["stage"]+"/"+r["cell"]
        codes[arm].setdefault(name, {})[k] = code
    return output, codes


def review(panel, file, labels):
    verdict = {}
    with file.open() as stream:
        for r in csv.DictReader(stream, delimiter="\t"):
            code = r["id"]
            require(code in panel and code not in verdict and r["label"] in labels and
                    r["reason"].strip() and None not in r, "Invalid interpretation")
            verdict[code] = r["label"]
    require(verdict.keys() == panel.keys(), "Missing interpretation")
    return verdict


def interpret(write=False, packet=False):
    sets, codes = panels()
    labels = dict(empty={"claim", "decline", "unclear"},
                  variants={"alias", "date", "other"})
    if packet:
        for name, data in sets.items():
            freeze(CACHE / f"{name}-review.json", data, True)
            print(name, len(data))
        return
    grades = {name: review(data, OUT / f"{name}.tsv", labels[name])
              for name, data in sets.items()}
    result = {}
    for arm, checks in codes.items():
        result[arm] = {name: Counter(grades[name][c] for c in checks.get(name, {}).values())
                       for name in sets}
        require(sum(result[arm]["empty"].values()) == 20, "Unmatched controls")
    freeze(OUT / "interpretation.json", dict(counts=result, mapping=codes,
                                            readings=fingerprint(grades)), write)
    print("Replayed descriptive classifications", len(result), "arms")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--packet", action="store_true")
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    interpret(args.write, args.packet)
