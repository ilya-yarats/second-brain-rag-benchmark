"""Replay rankings, evidence judgments and location checks from local artifacts."""

import argparse
import csv
import re
from collections import Counter
from pathlib import Path

from models import REVISIONS
from search import Index
from . import RESULTS, contains, digest, normalized, read, render, save
from .build import QUOTAS
from .verify import prompts

# Digest of the complete key rebuilt from the verified shard, including offsets
# and revision URLs that do not affect any ranking or score.
REFERENCE_SHA256 = "ab604595be69ca28ecfdb4c1a2e4034a2431cc3853258f33b39bccd66b6d226a"


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load_audit():
    audit = {}
    with (RESULTS / "audit.tsv").open(encoding="utf8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            k = row["passage"]
            require(k not in audit and row["label"] in {"S", "N", "U"} and row["reason"].strip(),
                    f"Invalid audit row {k}")
            audit[k] = row["label"]
    return audit


def rankings(case):
    docs = {k: {"title": case["title"], "body": text, "links": []}
            for k, text in case["passages"].items()}
    order = Index(docs).bm25(case["question"])
    preferred = sorted(order, key=lambda k: not contains(docs[k]["body"], case["answer"]))
    return {"bm25": order, "mention_first": preferred}


def reader_predictions(inputs, raw):
    require(raw["inputs_sha256"] == digest(render(inputs)), "Stale reader inputs")
    require(raw["reader"] == list(REVISIONS["reader3"]), "Unexpected reader")
    expected = dict(prompts(inputs))
    require(raw["results"].keys() == expected.keys(), "Missing or extra reader observations")
    predictions = {}
    for k, row in raw["results"].items():
        require(row["messages_sha256"] == digest(render(expected[k])), f"Stale prompt {k}")
        output = row["raw"].strip()
        predictions[k] = output if output in {"S", "N", "U"} else "invalid"
    return predictions


def held_out(votes, minimum=2):
    return {k for k, n in Counter(votes[1:]).items() if k >= 0 and n >= minimum}


def check_panel(inputs, refs, audit):
    require(inputs.keys() == refs.keys() and len(inputs) == sum(QUOTAS.values()), "Panel size")
    require(Counter(r["group"] for r in refs.values()) == QUOTAS, "Sampling quotas")
    for field in ("title", "question"):
        require(len({normalized(c[field]) for c in inputs.values()}) == len(inputs),
                f"Repeated {field}")
    seen = set()
    for key, case in inputs.items():
        ref, panel = refs[key], case["passages"]
        locs = ref["locators"]
        require(len(ref["votes"]) == 5 and re.fullmatch(
            r"https://en\.wikipedia\.org/w/index\.php\?title=[^&]+&oldid=\d+", ref["url"]),
            f"Bad provenance {key}")
        require(panel.keys() == locs.keys() and len(panel) == 3 and not seen.intersection(panel),
                f"Bad passage keys {key}")
        seen.update(panel)
        roles = {p["role"]: p for p in locs.values()}
        require(set(roles) == {"original", "adjacent", "third"} and
                len({p["candidate"] for p in locs.values()}) == 3, f"Bad roles {key}")
        original = roles["original"]
        require(original["candidate"] == ref["votes"][0] and
                abs(original["section"] - roles["adjacent"]["section"]) == 1,
                f"Bad reference or nonadjacent section {key}")
        require(not contains(case["question"], case["answer"]), f"Answer in question {key}")
        for k, text in panel.items():
            require(digest(text) == locs[k]["sha256"] and not contains(text, case["question"]),
                    f"Passage changed or question echoed {k}")
        reverse = dict(case, passages=dict(reversed(panel.items())))
        require(rankings(case) == rankings(reverse), f"Order-sensitive ranking {key}")
    require(seen == audit.keys(), "Missing or extra judgments")
    require(digest(render(refs)) == REFERENCE_SHA256, "Reference key differs from frozen panel")


def counts(rows, field):
    return dict(Counter(row[field] for row in rows))


def link_metrics(rows):
    eligible = [r for r in rows if r["held"] is not None]
    reachable = [r for r in eligible if r["reachable"]]
    return dict(n=len(rows), support=counts(rows, "audit"),
                exact=sum(r["exact"] for r in rows),
                held_n=len(eligible), held_reachable=len(reachable),
                held_hits=sum(r["held"] for r in eligible),
                held_support=counts([r for r in eligible if r["held"]], "audit"),
                supported_off_reference=sum(not r["held"] and r["audit"] == "S" for r in eligible),
                exact_support=counts([r for r in rows if r["exact"]], "audit"),
                reader_approved=counts([r for r in rows if r["reader"] == "S"], "audit"))


def sensitivity(inputs, refs, pairs):
    """Descriptive follow-up checks. The primary rule remains two votes."""
    strict = {k: held_out(v["votes"], 3) for k, v in refs.items()}
    no_title = [p for p in pairs if not contains(
        inputs[p["case"]]["title"], inputs[p["case"]]["answer"])]
    return dict(
        strict_n=sum(bool(candidates) for candidates in strict.values()),
        strict_hits={name: sum(
            refs[p["case"]]["locators"][p["passage"]]["candidate"] in strict[p["case"]]
            for p in pairs if p[name] == 1) for name in ("bm25", "mention_first")},
        excluding_answer_titles=dict(
            audit=counts(no_title, "audit"),
            approved={m: counts([p for p in no_title if p[m] == "S"], "audit")
                      for m in ("reader", "mention")}),
        all_neighbor_sections=counts([p for p in pairs if p["neighbor"]], "audit"))


def replay(inputs, refs, audit, raw):
    check_panel(inputs, refs, audit)
    pred = reader_predictions(inputs, raw)
    pairs = []
    for key, case in sorted(inputs.items()):
        orders = rankings(case)
        ref = refs[key]
        accepted = held_out(ref["votes"])
        origin = next(p["section"] for p in ref["locators"].values() if p["role"] == "original")
        reachable = any(p["candidate"] in accepted for p in ref["locators"].values())
        for k, text in sorted(case["passages"].items()):
            loc = ref["locators"][k]
            candidate = loc["candidate"]
            pairs.append(dict(
                case=key, passage=k, role=loc["role"], group=ref["group"],
                audit=audit[k], reader=pred[f"{key}/{k}"],
                mention="S" if contains(text, case["answer"]) else "N",
                neighbor=abs(loc["section"] - origin) == 1,
                exact=candidate == ref["votes"][0],
                held=candidate in accepted if accepted else None, reachable=reachable,
                **{name: order.index(k) + 1 for name, order in orders.items()}))
    controls = Counter(pred[f"{key}/empty"] for key in inputs)
    summary = dict(
        questions=len(inputs), pairs=len(pairs), audit=counts(pairs, "audit"),
        empty_context=dict(controls), sensitivity=sensitivity(inputs, refs, pairs),
        title_contains_answer=sum(contains(c["title"], c["answer"]) for c in inputs.values()),
        confusion={m: {label: counts([p for p in pairs if p["audit"] == label], m)
                       for label in ("S", "N", "U")} for m in ("mention", "reader")},
        locations={name: link_metrics([r for r in pairs if r[name] == 1])
                   for name in ("bm25", "mention_first")},
        by_role={role: link_metrics([r for r in pairs if r["role"] == role])
                 for role in ("original", "adjacent", "third")},
        repeat_alternatives=counts([r for r in pairs if not r["exact"] and r["mention"] == "S"],
                                   "audit"),
        top_changed=sum(p["bm25"] == 1 and p["mention_first"] != 1 for p in pairs))
    return {"pairs.json": pairs, "metrics.json": summary}


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--out", type=Path, help="Write results instead of checking")
    args = ap.parse_args()
    result = replay(read("inputs.json"), read("references.json"), load_audit(), read("reader.json"))
    for name, data in result.items():
        if args.out:
            save(args.out / name, data)
        else:
            require((RESULTS / name).read_text(encoding="utf8") == render(data), f"Drift in {name}")
        print(name, digest(render(data)))


if __name__ == "__main__":
    main()
