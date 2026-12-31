"""Stratified question resampling and equal-volume diagnostics for study 7."""
from collections import Counter
import random

from nq_200 import require
from nq_generation.paired import _interval
from . import ARMS
from .power import exact

FIELDS = ("delivered", "benefit", "harm", "unclear", "harm_or_unclear", "joint")
PAIRS = (("combined", "baseline"), ("search", "baseline"), ("check", "baseline"),
         ("combined", "search"), ("combined", "check"))


def evaluate(rows, n=10000):
    groups, items = {}, {}
    for row in rows:
        k, arm, g = row["k"], row["arm"], row["group"]
        cell = items.setdefault(k, {})
        require(arm in ARMS and arm not in cell and row["kind"] == "main" and
                g in ("answer", "null") and groups.setdefault(k, g) == g, "Bad matched panel")
        require(all(type(row[f]) is bool for f in FIELDS) and
                row["harm"] + row["unclear"] + row["benefit"] <= row["delivered"] and
                row["joint"] <= row["benefit"] and (g != "null" or not row["benefit"]) and
                row["harm_or_unclear"] == (row["harm"] or row["unclear"]), "Impossible score")
        cell[arm] = row
    require(items and all(set(cell) == set(ARMS) for cell in items.values()), "Missing comparison")
    for cell in items.values():
        for a, b in (("check", "baseline"), ("combined", "search")):
            require(not cell[a]["delivered"] or all(cell[a][f] == cell[b][f] for f in FIELDS),
                    "Verifier changed an answer")
    cols = [(a, f) for a in ARMS for f in FIELDS]
    blocks = [[cell for k, cell in sorted(items.items()) if groups[k] == g]
              for g in ("answer", "null")]
    vectors = [[tuple(cell[a][f] for a, f in cols) for cell in block] for block in blocks if block]
    original = [v for vec in vectors for v in vec]
    values = dict(zip(cols, zip(*original)))
    rng = random.Random(0)
    samples = [tuple(map(sum, zip(*original)))]
    for _ in range(n):
        draw = [item for block in vectors for item in rng.choices(block, k=len(block))]
        samples.append(tuple(map(sum, zip(*draw))))
    sums = dict(zip(cols, zip(*samples)))
    arms = {a: {f: _interval(sums[a, f]) for f in FIELDS} for a in ARMS}
    comparisons = {}
    for a, b in PAIRS:
        diff = comparisons[a+"-"+b] = {}
        for f in FIELDS:
            v = [x-y for x, y in zip(values[a, f], values[b, f])]
            counts = [x-y for x, y in zip(sums[a, f], sums[b, f])]
            diff[f] = dict(_interval(counts), introduced=v.count(1), lost=v.count(-1))
        diff["margin90"] = _interval([(10*x-9*y)/10 for x, y in
                                      zip(sums[a, "benefit"], sums[b, "benefit"])])
        diff["margin50"] = _interval([(2*x-y)/2 for x, y in
                                      zip(sums[a, "harm"], sums[b, "harm"])])
    main = comparisons["combined-baseline"]["harm"]
    expected = {a: Counter() for a in ARMS}
    volumes = {}
    for group, block in zip(("answer", "null"), blocks):
        available = {a: [r[a] for r in block if r[a]["delivered"]] for a in ARMS}
        limit = volumes[group] = min(map(len, available.values()))
        for a, pool in available.items():
            for f in FIELDS:
                expected[a][f] += limit * sum(r[f] for r in pool) / len(pool) if limit else 0
    return dict(arms=arms, pairs=comparisons, exact_p=exact(main["introduced"], main["lost"]),
                shifts=Counter(groups.values()), bootstrap=n, seed=0,
                matched=dict(volumes=volumes, expected=expected))
