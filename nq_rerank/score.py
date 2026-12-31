"""Rebuild permutations and paired decisions. No model, index or network required."""
import argparse
from collections import Counter
from math import fsum

from nq_200 import freeze, load, require
from nq_inpage.paired import compare
from nq_inpage.protocol import compact, catalog_for
from nq_inpage.score import position
from nq_search import sha
from nq_search.replay import RERANK, TOP

from . import ARMS, PANELS, OUT
from .data import prepare, targets
from .observe import questions
from .rank import orders, panel_features, train


def decide(panel, x, weights):
    qs = questions(panel)
    rankings = {k: orders(raw, weights) for k, raw in x.items()}
    _, gold = targets(panel, catalog_for("fresh" if panel == "fresh" else "old"))
    require(qs.keys() == x.keys() == gold.keys(), "Wrong decision keys")
    return {k: dict(question=qs[k], target=gold[k], arms=rankings[k]) for k in qs}


def analyze(rows, docs, baseline):
    refs = {k: row for k, row in rows.items() if row["target"] is not None}
    base = {k: row["arms"]["baseline"] for k, row in rows.items()}
    n, available = len(refs), sum(r["target"] in base[k] for k, r in refs.items())
    require(n == baseline["n"] and available == baseline["reachable"]
            and len(rows) == baseline["total"], "Changed reference sample")
    metrics, comparisons = {}, {}
    for arm in ARMS:
        ranked = {k: row["arms"][arm] for k, row in rows.items()}
        require(all(len(seq) == RERANK and len(set(seq)) == RERANK and set(seq) == set(base[k])
                    for k, seq in ranked.items()), "Lost or substituted candidate")
        ranks = {k: position(r["target"], ranked[k][:TOP]) for k, r in refs.items()}
        hits = sum(x is not None for x in ranks.values())
        changed = [k for k in rows if set(ranked[k][:TOP]) != set(base[k][:TOP])]
        tokens = [sum(len(docs[p]["body"].split()) for p in order[:TOP]) for order in ranked.values()]
        require(hits <= available and max(tokens) <= 900, "Impossible hit count or display budget")
        metrics[arm] = dict(first=list(ranks.values()).count(1), hits=hits,
                            mrr=fsum(1/x for x in ranks.values() if x)/n,
                            conditional=hits/available, changed=len(changed),
                            null_changed=sum(k not in refs for k in changed),
                            mean_tokens=round(fsum(tokens)/len(rows), 2), max_tokens=max(tokens))
        if arm == "baseline":
            require(hits == baseline["hits"], "Baseline changed")
            before = ranks
        else:
            pair = comparisons[arm] = compare(before, ranks)
            pair["gain_ranks"] = dict(Counter(str(position(refs[k]["target"], base[k]))
                                             for k in pair["gains"]))
    return dict(**baseline, arms=metrics, comparisons=comparisons)


def negative_overlap(training, evaluation, docs):
    """Which held-out references occurred as negatives for a different training query?"""
    seen = set()
    for r in training.values():
        ids = r["arms"]["baseline"]
        if r["target"] in ids:
            seen.update(p for p in ids if p != r["target"])
    def url(p):
        return docs[p]["locators"][0]["url"]
    revisions = {url(p) for p in seen}
    outcomes = {}
    for k, row in evaluation.items():
        p = row["target"]
        if p is None:
            continue
        bucket = "same_passage" if p in seen else "same_article" if url(p) in revisions else "neither"
        outcomes[k] = bucket
    return outcomes


def exposure(training, evaluation, docs):
    groups = {}
    for k, bucket in negative_overlap(training, evaluation, docs).items():
        row = evaluation[k]
        group = groups.setdefault(bucket, dict(n=0, baseline=0, learned=0))
        group["n"] += 1
        for arm in ("baseline", "learned"):
            group[arm] += row["target"] in row["arms"][arm][:TOP]
    return groups


def manifest(write):
    files = ["baseline", "model", "passages", "queries", "key", "excluded", "index",
             "reserve-pool", "summary"]
    files += [f"{panel}-{name}" for panel in PANELS
              for name in ("run", "sentences", "decisions", "metrics")]
    freeze(OUT / "manifest.json", {n+".json": sha(OUT / (n+".json")) for n in files}, write)


def evaluate(write=False):
    if not write:
        manifest(False)
    stats = prepare()
    docs = load(OUT / "passages.json")
    training = panel_features("old", docs)
    model = train(training, write)
    panels = {}
    for panel in PANELS:
        features = training if panel == "old" else panel_features(panel, docs)
        rows = decide(panel, features, model["weights"])
        compact(OUT / f"{panel}-decisions.json", rows, write)
        if panel == "old":
            fitted = rows
        m = analyze(rows, docs, stats[panel])
        if panel != "old":
            m["training_negatives"] = exposure(fitted, rows, docs)
        freeze(OUT / f"{panel}-metrics.json", m, write)
        panels[panel] = m
        print(panel, m["n"], "references,", m["reachable"], "available")
        for arm in ARMS:
            score = m["arms"][arm]
            pair = m["comparisons"].get(arm)
            print(arm, score["first"], score["hits"], round(score["mrr"], 4),
                  [len(pair["gains"]), len(pair["losses"]), pair["ci"], pair["p"]] if pair else "")
    primary = panels["reserve"]["comparisons"]["learned"]
    replay = panels["fresh"]["comparisons"]["learned"]
    summary = dict(primary_delta=primary["delta"], p=primary["p"], replay_delta=replay["delta"],
                   advance=primary["delta"] > 0 and primary["p"] < .05 and replay["delta"] > 0)
    freeze(OUT / "summary.json", summary, write)
    manifest(write)
    return summary


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true")
    print(evaluate(parser.parse_args().write))
