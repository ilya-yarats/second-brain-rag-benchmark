"""Paired top-five retrieval changes for questions with a reference."""
import random
from math import fsum

from nq_200 import require
from nq_final.power import exact
from nq_generation.paired import _interval


def compare(baseline, method):
    """Compare method minus baseline. Exclude null questions upstream.

    Each value is the first reference hit (1–5) or None for a miss.
    Only the top-one and reciprocal-rank deltas are means.
    """
    for ranks in (baseline, method):
        require(isinstance(ranks, dict) and ranks, "Expected a nonempty rank dictionary")
        require(all(isinstance(k, str) and k.strip() for k in ranks), "Invalid question key")
        require(all(r is None or (type(r) is int and 1 <= r <= 5) for r in ranks.values()),
                "Expected rank 1–5 or None")
    require(baseline.keys() == method.keys(), "Mismatched question keys")
    keys = sorted(baseline)
    n = len(keys)
    before = {k for k in keys if baseline[k] is not None}
    after = {k for k in keys if method[k] is not None}
    gains = sorted(after - before)
    losses = sorted(before - after)
    delta = len(after) - len(before)

    # Sample each question's paired difference, including zero changes.
    changes = [(k in after) - (k in before) for k in keys]
    rng = random.Random(0)
    samples = [delta]
    samples.extend(sum(rng.choices(changes, k=n)) for _ in range(10000))

    def reciprocal(rank):
        return 1 / rank if rank is not None else 0.

    return dict(n=n, before=len(before), after=len(after), gains=gains, losses=losses,
                delta=delta, ci=_interval(samples)["ci"], p=exact(len(gains), len(losses)),
                top1_delta=sum((method[k] == 1) - (baseline[k] == 1) for k in keys) / n,
                mrr5_delta=fsum(reciprocal(method[k]) - reciprocal(baseline[k]) for k in keys) / n)
