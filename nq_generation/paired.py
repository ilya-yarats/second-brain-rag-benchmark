"""Paired, stratified question-count intervals for the fresh main experiment."""
import random
from collections import Counter

from nq_200 import QUOTAS, require
from .design import CORE, CORE_CELLS, OTHERS, cells

ARMS = tuple(f"{s}/{c}" for s in CORE + OTHERS for c in cells(s))
METRICS = ("benefit", "harm")
# Each primary margin averages four matched differences in the 2 x 2 x 2 grid.
PRIMARY = {
    "format": [(f"{s}/json-{p}", f"{s}/text-{p}") for s in CORE for p in ("original", "explicit")],
    "policy": [(f"{s}/{f}-explicit", f"{s}/{f}-original") for s in CORE for f in ("text", "json")],
    "size": [(f"reader3/{c}", f"reader/{c}") for c in CORE_CELLS],
}
PAIRS = [p for margin in PRIMARY.values() for p in margin] + [
    (f"{s}/schema-original", f"{s}/json-original") for s in CORE
] + [(f"{s}/json-original", f"{s}/text-original") for s in OTHERS]


def _panel(rows):
    groups, panel = {}, {}
    for r in rows:
        require({"stage", "cell", "group", "k", *METRICS} <= r.keys(), "Missing paired fields")
        k, group = r["k"], r["group"]
        arm = f"{r['stage']}/{r['cell']}"
        require(arm in ARMS and r.get("kind", "main") == "main", "Unexpected arm or control")
        require(group in QUOTAS and groups.setdefault(k, group) == group, "Invalid stratum")
        require(arm not in panel.setdefault(k, {}), "Duplicate question and arm")
        require(all(type(r[m]) is bool for m in METRICS), "Expected boolean outcomes")
        require(not (r["benefit"] and r["harm"]), "Conflicting outcomes")
        panel[k][arm] = (group != "null" and r["benefit"], r["harm"])

    sizes = Counter(groups.values())
    require(sizes.keys() == QUOTAS.keys(), "Missing stratum")
    require(all(len(q) == len(ARMS) for q in panel.values()), "Missing arm for a question")
    # One vector carries both metrics for every arm through each shared draw.
    vectors = {k: tuple(v for a in ARMS for v in panel[k][a]) for k in sorted(panel)}
    blocks = [[v for k, v in vectors.items() if groups[k] == g] for g in QUOTAS]
    return dict(sizes), blocks


def _interval(series, comparisons=1):
    """First entry is observed. Use nearest ranks at alpha/2 and 1-alpha/2."""
    ordered = sorted(series[1:])
    n = len(ordered)
    denominator = 40 * comparisons  # alpha = 0.05 / comparisons
    lo = ordered[(n - 1) // denominator]
    hi = ordered[(n * (denominator - 1) - 1) // denominator]
    return dict(count=series[0], ci=[lo, hi], level=1 - .05 / comparisons, degenerate=lo == hi)


def compute(rows, n=10000, seed=0):
    """Use all main arms. Gains/losses count 0→1/1→0 for the named outcome.

    Benefit excludes null questions. Harm includes them, so a harm gain is
    an additional unsupported delivery. The caller verifies frozen cohort IDs.
    """
    require(type(n) is int and n > 0 and type(seed) is int, "Invalid bootstrap parameters")
    sizes, blocks = _panel(rows)
    rng = random.Random(seed)
    observed = [v for block in blocks for v in block]

    def totals(sample):
        return tuple(map(sum, zip(*sample)))

    samples = [totals(observed)]
    for _ in range(n):
        samples.append(totals([v for block in blocks for v in rng.choices(block, k=len(block))]))

    columns = [(a, m) for a in ARMS for m in METRICS]
    values = dict(zip(columns, zip(*observed)))
    counts = dict(zip(columns, zip(*samples)))
    arms = {a: {m: _interval(counts[a, m]) for m in METRICS} for a in ARMS}
    pairs, deltas = {}, {}
    for a, b in PAIRS:
        pair = pairs[f"{a} - {b}"] = {}
        for m in METRICS:
            change = [x - y for x, y in zip(values[a, m], values[b, m])]
            delta = [x - y for x, y in zip(counts[a, m], counts[b, m])]
            deltas[a, b, m] = delta
            pair[m] = dict(_interval(delta), gains=change.count(1), losses=change.count(-1))

    primary = {}
    for name, margin in PRIMARY.items():
        primary[name] = {}
        for m in METRICS:
            # Averaging paired totals equals summing within-question differences
            # averaged over the other factors, since every draw shares its keys.
            matched = zip(*(deltas[a, b, m] for a, b in margin))
            effect = [sum(d) / len(margin) for d in matched]
            primary[name][m] = _interval(effect, len(PRIMARY) if m == "benefit" else 1)

    total = len(observed)
    denominators = dict(benefit=total - sizes["null"], harm=total)
    return dict(n=n, seed=seed, strata=sizes, denominators=denominators,
                primary=primary, arms=arms, pairs=pairs)
