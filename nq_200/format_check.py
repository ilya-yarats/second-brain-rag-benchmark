"""Post hoc prefix diagnostic. Never replace or rescore the primary outputs."""
import argparse
import re
from collections import Counter
from pathlib import Path

from . import CACHE, OUT, freeze, load, norm, require
from .panels import blinded
from .run import check_results, infer, judge_input, parse
from .score import grade, ledger, location, matrix

FOLDER = OUT / "format"


def failure(text):
    text = text.strip()
    if "UNKNOWN" in text:
        return "mixed", None
    if not re.search(r"\[\d+\]", text):
        return "uncited", None
    if text.count("[") > 1:
        return "multiple", None
    if "\n" in text:
        return "multiline", None
    m = re.fullmatch(r"\[([1-5])\]\s*([^\[\]\r\n]+)", text)
    if m and m[2].strip():
        return "prefix", (int(m[1])-1, m[2].strip())
    return "other", None


def prepare():
    qs, ranks, docs = load("queries.json"), load("ranking.json"), load("passages.json")
    categories, prefix, inputs = {}, {}, {}
    for k, row in load("generation.json")["results"].items():
        if parse(row["raw"])[0] != "malformed":
            continue
        reason, parsed = failure(row["raw"])
        categories[k] = reason
        if parsed:
            i, answer = parsed
            pid = ranks[k][i]
            prefix[k] = dict(answer=answer, pid=pid)
            inputs[k] = judge_input(qs[k], answer, docs[pid])
    return categories, prefix, inputs


def summarize():
    categories, prefix, inputs = prepare()
    panel, keys = blinded(inputs)
    audit1, audit2 = [ledger(f"format/audit_{letter}.tsv", panel.keys()) for letter in "ab"]
    batch = load("format/prefix.json")
    check_results(batch, inputs, "reader3")
    refs, docs = load("key.json"), load("passages.json")
    for k, row in prefix.items():
        code = keys[k]
        a, b = audit1[code], audit2[code]
        ref = refs[k]
        row.update(code=code, a=a, b=b, audit=a if a == b else "U",
                   verdict=grade(batch["results"][k]["raw"]),
                   exact=norm(row["answer"]) == norm(ref["answer"]) if ref["answer"] else None,
                   location=location(docs[row["pid"]], ref) if ref["answer"] else None)
    require(not (set(prefix) & set(load("verification.json")["results"])), "Overlapping passes")
    return dict(failures=categories, counts=Counter(categories.values()), prefix=prefix,
                reader_matrix=matrix(prefix.values(), "audit", "verdict"))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--packet", action="store_true")
    ap.add_argument("--models", type=Path)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    if args.packet:
        freeze(CACHE / "prefix-blind.json", blinded(prepare()[2])[0], True)
    elif args.models:
        infer(args.models.resolve(), "prefix", CACHE, prepare()[2])
    else:
        freeze(FOLDER / "review.json", summarize(), args.write)
