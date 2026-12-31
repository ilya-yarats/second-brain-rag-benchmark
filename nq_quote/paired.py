"""Paired count differences on fresh main questions, keeping inactive rows."""
import random
from fractions import Fraction

from nq_200 import QUOTAS, require
from nq_generation.paired import _interval

MODELS = ("3b", "7b")
ARMS = ("base", "check", "ask", "literal", "verified")
METRICS = ("delivered", "harm", "benefit", "unclear", "harm_or_unclear")
FILTERS = (("check", "base"), ("literal", "ask"), ("verified", "literal"))
PRIMARY = ("verified", "base")
PAIRS = (("ask", "base"), *FILTERS, PRIMARY, ("verified", "check"))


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

    blocks = {g: [] for g in QUOTAS}
    for k in sorted(panel):
        cells = panel[k]
        require(len(cells) == len(MODELS) * len(ARMS), "Missing arm or model for a question")
        for model in MODELS:
            for later, earlier in FILTERS:
                a, b = cells[model, later], cells[model, earlier]
                require(not a["delivered"] or all(a[m] == b[m] for m in METRICS),
                        f"{later} is not an unchanged subset of {earlier}")
        blocks[groups[k]].append(cells)
    require(all(blocks.values()), "Missing stratum")
    return blocks


def _random_subset(blocks, model, later, earlier):
    """Exact conditional mean if we retained the same number at random per group."""
    expected = dict(harm=Fraction(), benefit=Fraction())
    for block in blocks.values():
        pool = [q[model, earlier] for q in block if q[model, earlier]["delivered"]]
        kept = sum(q[model, later]["delivered"] for q in block)
        if pool:
            for metric in expected:
                expected[metric] += Fraction(kept * sum(r[metric] for r in pool), len(pool))
    return {m: float(value) for m, value in expected.items()}


def compute(rows, n=10000, seed=0):
    """Compare later minus earlier. The caller verifies the frozen cohort IDs.

    Gains mean 0 to 1 even for harm. Counts use all questions except that
    benefit has no null cases. A degenerate interval flags coincident endpoints,
    which do not imply certainty. Only primary harm adjusts for both models.
    """
    require(type(n) is int and n > 0 and type(seed) is int, "Invalid bootstrap parameters")
    blocks = _panel(rows)
    columns = [(model, arm, m) for model in MODELS for arm in ARMS for m in METRICS]
    # One vector per question. The entire vector follows each stratified draw.
    vectors = [[tuple(q[model, arm][m] for model, arm, m in columns) for q in block]
               for block in blocks.values()]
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
        pairs, baseline = {}, {}
        for later, earlier in PAIRS:
            name = f"{later}-{earlier}"
            pair = pairs[name] = {}
            if (later, earlier) in FILTERS:
                baseline[name] = _random_subset(blocks, model, later, earlier)
            for m in METRICS:
                a, b = (model, later, m), (model, earlier, m)
                change = [x - y for x, y in zip(values[a], values[b])]
                delta = [x - y for x, y in zip(counts[a], counts[b])]
                pair[m] = dict(_interval(delta), gains=change.count(1), losses=change.count(-1))
                if (later, earlier) == PRIMARY and m == "harm":
                    primary = _interval(delta, len(MODELS))
        models[model] = dict(arms=arms, pairs=pairs, primary=primary, random=baseline)

    sizes = {g: len(block) for g, block in blocks.items()}
    denominators = dict.fromkeys(METRICS, len(observed))
    denominators["benefit"] -= sizes["null"]
    return dict(n=n, seed=seed, strata=sizes, denominators=denominators, models=models)
