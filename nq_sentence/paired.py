"""Paired count differences for filters of the same frozen base answers."""
import random

from nq_200 import QUOTAS, require
from nq_generation.paired import _interval
from nq_quote.paired import METRICS, MODELS, _random_subset

ARMS = ("base", "sentence", "neighbors", "paragraph")
PRIMARY = ("neighbors", "sentence")
ENDPOINTS = ("benefit", "harm")
PAIRS = (("sentence", "base"), ("neighbors", "base"), ("paragraph", "base"),
         PRIMARY, ("neighbors", "paragraph"), ("sentence", "paragraph"))


def _panel(rows):
    groups, panel = {}, {}
    fields = {"k", "group", "model", "arm", *METRICS[:-1]}
    for r in rows:
        require(isinstance(r, dict) and fields <= r.keys(), "Missing paired fields")
        k, g, model, arm = r["k"], r["group"], r["model"], r["arm"]
        require(isinstance(k, str) and k.strip(), "Invalid question key")
        require(isinstance(g, str) and g in QUOTAS and groups.setdefault(k, g) == g,
                "Invalid or inconsistent stratum")
        require(model in MODELS and arm in ARMS and r.get("kind", "main") == "main",
                "Unexpected model, arm or control")
        cells = panel.setdefault(k, {})
        require((model, arm) not in cells, "Duplicate question, model and arm")
        require(all(type(r[m]) is bool for m in METRICS[:-1]), "Expected boolean outcomes")
        require(r["harm"] + r["benefit"] + r["unclear"] <= r["delivered"],
                "Conflicting outcomes or outcome without delivery")
        require(g != "null" or not r["benefit"], "Benefit requires a reference")
        cells[model, arm] = {**r, "harm_or_unclear": r["harm"] or r["unclear"]}

    require(panel, "Empty paired panel")
    blocks = {g: [] for g in QUOTAS}
    for k in sorted(panel):
        cells = panel[k]
        require(len(cells) == len(MODELS) * len(ARMS), "Missing arm or model for a question")
        for model in MODELS:
            base = cells[model, "base"]
            for arm in ARMS[1:]:
                kept = cells[model, arm]
                require(not kept["delivered"] or all(kept[m] == base[m] for m in METRICS),
                        f"{arm} is not an unchanged subset of base")
        blocks[groups[k]].append(cells)
    return blocks


def compute(rows, n=10000, seed=0):
    """Compare later minus earlier. The caller verifies the frozen cohort IDs.

    Gains count 0 to 1 even for harm. Benefit excludes null questions.
    Only neighbors minus sentence on benefit and harm has Bonferroni
    intervals across both models and both endpoints. All others are descriptive.
    """
    require(type(n) is int and n > 0 and type(seed) is int, "Invalid bootstrap parameters")
    blocks = _panel(rows)
    columns = [(model, arm, m) for model in MODELS for arm in ARMS for m in METRICS]
    # Sampling a whole question keeps all arms, models and endpoints paired.
    vectors = [[tuple(q[model, arm][m] for model, arm, m in columns) for q in block]
               for block in blocks.values() if block]
    observed = [v for block in vectors for v in block]
    values = dict(zip(columns, zip(*observed)))
    rng = random.Random(seed)
    samples = [tuple(map(sum, values.values()))]
    for _ in range(n):
        draw = [v for block in vectors for v in rng.choices(block, k=len(block))]
        samples.append(tuple(map(sum, zip(*draw))))
    counts = dict(zip(columns, zip(*samples)))

    models = {}
    for model in MODELS:
        arms = {a: {m: _interval(counts[model, a, m]) for m in METRICS} for a in ARMS}
        baseline = {a: _random_subset(blocks, model, a, "base") for a in ARMS[1:]}
        pairs = {}
        for later, earlier in PAIRS:
            pair = pairs[f"{later}-{earlier}"] = {}
            for m in METRICS:
                a, b = (model, later, m), (model, earlier, m)
                change = [x - y for x, y in zip(values[a], values[b])]
                delta = [x - y for x, y in zip(counts[a], counts[b])]
                primary = (later, earlier) == PRIMARY and m in ENDPOINTS
                comparisons = len(MODELS) * len(ENDPOINTS) if primary else 1
                pair[m] = dict(_interval(delta, comparisons),
                               gains=change.count(1), losses=change.count(-1))
        models[model] = dict(arms=arms, pairs=pairs, random=baseline)

    sizes = {g: len(block) for g, block in blocks.items()}
    denominators = dict.fromkeys(METRICS, len(observed))
    denominators["benefit"] -= sizes["null"]
    return dict(n=n, seed=seed, strata=sizes, denominators=denominators, models=models)
