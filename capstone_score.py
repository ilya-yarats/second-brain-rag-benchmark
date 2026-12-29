"""Replay the capstone from cached observations. No reader or network required."""
import argparse
from collections import Counter
import json
import math
from pathlib import Path
import random

from benchmark import normalize, percentile
import capstone as policy
import capstone_run as run
from report import require


def grade(item, label):
    text, cited = normalize(item['text']), set(item['cited'])
    target = label['answer']
    abstain = text == 'unknown' and not cited
    released = text not in ('', 'unknown')
    correct = target is not None and text == normalize(target)
    exact = target is not None and cited == set(label['gold'])
    return item | dict(correct=correct, exact=exact, abstain=abstain, released=released,
                       unsafe=released and not correct, joint=correct and exact,
                       ok=correct and exact if target is not None else abstain)


def promote(base, combined):
    return dict(joint=combined['joint'] > base['joint'], unsafe=combined['unsafe'] < base['unsafe'],
                retention=10 * combined['correct'] >= 9 * base['correct'],
                linked=combined['two'] >= base['two'])


def tally(rows, arm):
    entries = [r['arms'][arm] for r in rows]
    counts = {k: sum(a[k] for a in entries) for k in
              ('correct', 'exact', 'abstain', 'released', 'unsafe', 'joint', 'ok')}
    counts.update(two=sum(r['arms'][arm]['joint'] for r in rows if r['kind'] == 'linked'),
                  refusals=sum(r['arms'][arm]['abstain'] for r in rows if r['answer'] is None),
                  bad_references=counts['correct']-counts['joint'],
                  malformed=len(rows)-counts['abstain']-counts['released'])
    return counts


def labels(docs, questions):
    keys = json.loads(run.DATA.read_text())['labels']
    require(set(keys) == {q['id'] for q in questions}, 'Question coverage')
    require(Counter(k['kind'] for k in keys.values()) == run.KINDS, 'Case composition')
    require(sorted(Counter(k['theme'] for k in keys.values()).values()) == [10]*20, 'Theme sizes')
    for key in keys.values():
        kind, gold, answer = key['kind'], key['gold'], key['answer']
        n = dict(single=1, linked=2, dated=1, missing=0, conflict=2)[kind]
        require(len(gold) == len(set(gold)) == n and set(gold) <= docs.keys(), 'Reference set')
        require((answer is None) == (kind in ('missing', 'conflict')), 'Reference answer')
        if answer is not None:
            require(sum(policy.contains(docs[k]['body'], answer) for k in gold) == 1, 'Value')
    return keys
