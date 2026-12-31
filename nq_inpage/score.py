"""Offline replay of the fixed-budget study, including candidate and miss accounting."""
import argparse
from collections import Counter
from math import fsum
from pathlib import Path
from statistics import median

from nq_200 import freeze, load, require
from nq_final import OUT as V2, SEARCH
from nq_generation.cohort import revision
from nq_search import sha
from nq_search.replay import RERANK, TOP
from . import OUT
from .paired import compare
from .protocol import (ARMS, PANELS, bindings, catalog_entry, catalog_for, historical,
                       pages, rankings, source)


def position(target, order):
    return order.index(target)+1 if target in order else None


def classify(target, arms, catalog, first):
    if target is None:
        return "null"
    if target in arms["baseline"]:
        return "hit"
    visible = {catalog[p][0] for p in arms["baseline"]}
    if catalog[target][0] not in visible:
        return "absent"
    return "ranked" if target in first else "outside"


def references(panel, catalog):
    folder = V2 if panel == "old" else OUT
    meta, queries = source(panel)
    require(sha(folder/"key.json") == meta["key_sha256"], "Reference drift")
    refs = load(folder/"key.json")
    require(refs.keys() == queries.keys(), "Mismatch between keys and queries")
    by_location = {(page, number): p for p, (page, number, _) in catalog.items()}
    targets = {}
    for k, r in refs.items():
        if r["group"] == "null":
            require(not r["locations"] and not r["answer"], "Invalid null")
            targets[k] = None
        else:
            require(r["group"] == "answer" and r["answer"] and len(r["locations"]) == 1,
                    "Expected one reference")
            targets[k] = by_location[int(revision(r["url"])), r["locations"][0]]
    return queries, refs, targets


def decisions(panel, records, catalog):
    grouped = pages(catalog)
    queries, refs, targets = references(panel, catalog)
    require(records.keys() == queries.keys(), "Missing or unexpected questions")
    previous, frozen = historical() if panel == "old" else ({}, {})
    rows, displayed, unique = {}, set(), 0
    for k, row in sorted(records.items()):
        arms, expanded, extra = rankings(row, catalog, grouped)
        first = [p for p, _ in row["dense"][:RERANK]]
        if previous:
            prev = previous[k]
            n = min(len(row["dense"]), len(prev["dense"]))
            require(row["dense"][:n] == prev["dense"][:n] and
                    {p: row["ce"][p] for p in first} == {p: dict(prev["ce"])[p] for p in first}
                    and arms["baseline"] == frozen[k], "Historical ranking drift")
        target = targets[k]
        stage = classify(target, arms, catalog, first)
        require(target not in arms["page"] or stage in ("hit", "outside"), "Impossible page gain")
        require((stage != "absent" or target not in arms["fusion"]) and
                (stage != "outside" or target in expanded), "Incorrect page routing")
        rows[k] = dict(question=queries[k], group=refs[k]["group"], target=target,
                       stage=stage, arms=arms, extra=extra, expanded_rank=position(target, expanded))
        displayed.update(p for order in arms.values() for p in order)
        if target:
            displayed.add(target)
        unique += len(row["ce"])-RERANK
    return rows, refs, displayed, unique


def summarize(rows, catalog):
    main = {k: row for k, row in rows.items() if row["target"] is not None}
    stages = Counter(r["stage"] for r in rows.values())
    ranks = {arm: {k: position(r["target"], r["arms"][arm]) for k, r in main.items()}
             for arm in ARMS}
    scores, pairs = {}, {}
    for arm in ARMS:
        values = list(ranks[arm].values())
        lengths = [sum(catalog[p][2] for p in r["arms"][arm]) for r in rows.values()]
        require(max(lengths) <= 900, "Context limit")
        changed = [r for r in rows.values() if set(r["arms"][arm]) != set(r["arms"]["baseline"])]
        scores[arm] = dict(hits=sum(bool(x) for x in values), first=values.count(1),
                           mrr=fsum(1/x for x in values if x)/len(values),
                           changed=len(changed), null_changed=sum(r["stage"]=="null" for r in changed),
                           avg_tokens=round(sum(lengths)/len(lengths), 2), max_tokens=max(lengths))
        if arm != "baseline":
            pair = pairs[arm] = compare(ranks["baseline"], ranks[arm])
            pair["gains_by_stage"] = Counter(rows[k]["stage"] for k in pair["gains"])
    pairs["page_vs_global"] = compare(ranks["global"], ranks["page"])
    for arm in ("page", "fusion"):
        require(scores[arm]["hits"] <= len(main)-stages["absent"], "Impossible revision gain")
    gains = pairs["page"]["gains"]
    require(all(rows[k]["stage"] == "outside" for k in gains), "Impossible recovery")
    missed = [r["expanded_rank"] for r in main.values() if r["stage"] == "outside"]
    require(all(missed), "Unscored reachable paragraph")
    buckets = Counter("1-5" if n <= TOP else "6-20" if n <= RERANK else "21+" for n in missed)
    cost = [r["extra"] for r in rows.values()]
    return dict(total=len(rows), n=len(main), stages=stages, arms=scores, comparisons=pairs,
                outside_ranks=buckets, extras=dict(total=sum(cost), median=median(cost),
                max=max(cost), zero=cost.count(0)), ceiling=stages["hit"]+stages["outside"],
                advance=pairs["page"]["delta"] > 0 and pairs["page"]["p"] < .05
                        and pairs["page_vs_global"]["delta"] > 0)


def assess(panel, root=None, write=False):
    run = load(OUT/f"{panel}-run.json")
    require(bindings(panel) == run["binding"], "Observation hashes changed")
    catalog = catalog_for(panel)
    records = load(OUT/f"{panel}-observations.json")
    rows, refs, displayed, unique = decisions(panel, records, catalog)
    require(run["timing"]["extra"]["pairs"] == unique and
            (panel == "old" or run["timing"]["baseline"]["pairs"] == RERANK*len(rows)),
            "Mismatched work counts")
    evidence = OUT/f"{panel}-passages.json"
    if root:
        from .retrieve import corpus, lexical
        docs = corpus(panel, root)
        require({p: catalog_entry(p, d) for p, d in docs.items()} == catalog, "Catalog drift")
        for k, r in records.items():
            require(r["lexical"] == lexical(rows[k]["question"], docs, r["lexical"]), "BM25 drift")
        freeze(evidence, {p: docs[p] for p in displayed}, write)
    docs = load(evidence)
    require(docs.keys() == displayed and all(catalog_entry(p, d) == catalog[p]
            for p, d in docs.items()), "Changed evidence or locator")
    for k, r in rows.items():
        if r["target"]:
            loc = docs[r["target"]]["locators"][0]
            require(loc["url"] == refs[k]["url"] and loc["candidate"] in refs[k]["locations"]
                    and loc["title"] == refs[k]["title"], "Reference location mismatch")
    metrics = summarize(rows, catalog)
    if panel == "old":
        require(metrics["stages"]["hit"] == 330 and metrics["stages"]["absent"] == 10 and
                metrics["n"] == 400 and len(rows) == 500, "Baseline was not reproduced")
    freeze(OUT/f"{panel}-decisions.json", rows, write)
    freeze(OUT/f"{panel}-metrics.json", metrics, write)
    print(panel, len(rows), "queries,", metrics["stages"], "new target ranks", metrics["outside_ranks"])
    for arm in ARMS:
        s = metrics["arms"][arm]
        change = metrics["comparisons"].get(arm)
        print(arm, s["first"], s["hits"], round(s["mrr"], 4),
              [len(change["gains"]), len(change["losses"]), change["ci"], change["p"]] if change else "")
    return metrics


def manifest(write):
    files = [OUT/name for name in ("index.json", "key.json", "queries.json", "excluded.json")]
    files.extend(OUT/f"{p}-{n}.json" for p in PANELS for n in
                 ("catalog", "observations", "run", "passages", "decisions", "metrics"))
    files.extend(V2/f for f in ("queries.json", "key.json", "index.json"))
    files.extend(SEARCH/("final"+suffix+".json") for suffix in ("", "-candidates", "-run"))
    freeze(OUT/"manifest.json", {p.parent.name+"/"+p.name: sha(p) for p in files}, write)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--v2", type=Path, help="Also replay local BM25 and check all source metadata")
    parser.add_argument("--write", action="store_true")
    args = parser.parse_args()
    if args.write:
        require(args.v2, "Writing requires the original local corpus")
    for split in PANELS:
        assess(split, args.v2.resolve() if args.v2 else None, args.write)
    manifest(args.write)
