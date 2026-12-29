"""Benchmark warmed, single-query retrieval on the fixed public fixture."""
import argparse
import math
import random
import re
import time
from collections import defaultdict
from pathlib import Path
from statistics import mean

from dataio import ROOT, dataset_id, dump, load
from reader import parse
from search import methods


def retrieval(ranking, gold):
    """First-hit and complete-evidence metrics have different denominators."""
    if not gold:
        return {}
    ranks = sorted(ranking.index(g) + 1 for g in gold if g in ranking)
    found = [r for r in ranks if r <= 5]
    dcg = lambda rs: sum(1 / math.log2(r + 1) for r in rs)
    return dict(hit1=int(1 in ranks), hit5=int(bool(found)), complete5=int(len(found) == len(gold)),
                recall5=len(found) / len(gold), rr=1 / ranks[0] if ranks else 0,
                ndcg5=dcg(found) / dcg(range(1, min(5, len(gold)) + 1)))


def normalize(text):
    return ' '.join(re.findall(r"\w+", text.casefold()))


def generation(output, context, case):
    answer, cited = parse(output, context)
    evidence = set(case['gold'])
    exact = normalize(answer) == normalize(case['answer'])
    if not evidence:
        return {"abstain": int(exact and not cited)}
    correct = cited == evidence
    return dict(em=int(exact), citation_complete=int(evidence <= cited),
                citations=int(correct), grounded=int(exact and correct))


def averages(rows):
    grouped = defaultdict(list)
    for row in rows:
        for k, v in row.items():
            grouped[k].append(v)
    return {k: round(mean(v), 6) for k, v in grouped.items()}


def percentile(values, p):
    return sorted(values)[math.ceil(p * len(values)) - 1]


def benchmark(variants, cases, repeats):
    if repeats < 1:
        raise ValueError("repeats must be positive")
    result = {'dataset': dataset_id(), 'repeats': repeats, 'rankings': {}, 'latency_ms': {}}
    rng = random.Random(17)
    for name, rank in variants.items():
        # One complete warm-up, outside the timings. Retain full ranks for untruncated MRR.
        reference = {c['id']: rank(c['query']) for c in cases}
        result['rankings'][name] = reference
        durations = []
        order = cases.copy()
        for _ in range(repeats):
            rng.shuffle(order)
            for c in order:
                start = time.perf_counter_ns()
                ranking = rank(c['query'])
                durations.append((time.perf_counter_ns() - start) / 1e6)
                if ranking != reference[c['id']]:
                    raise RuntimeError('Unstable ranking')
        result['latency_ms'][name] = [round(d, 6) for d in durations]
        print(name, averages([retrieval(reference[c['id']], c['gold']) for c in cases]),
              'p95', round(percentile(durations, .95), 3), flush=True)
    return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--models', type=Path)
    ap.add_argument('--out', type=Path, default=ROOT / 'run')
    ap.add_argument('--repeats', type=int, default=5)
    args = ap.parse_args()
    docs, cases = load()
    variants = methods(docs, args.models / 'dense' if args.models else None)
    result = benchmark(variants, cases, args.repeats)
    args.out.mkdir(exist_ok=True, parents=True)
    dump(args.out / 'retrieval.json', result)
