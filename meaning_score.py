"""Replay Experiment 12, keeping reports, wordings and their counterfactuals paired."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import meaning_margin as margin
import meaning_run as run
from bridge_score import table
from report import require
from verify_score import counts

METHODS = {'lexical': 'Word overlap', 'direct1': 'Direct 1.5B', 'parts1': 'Split 1.5B',
           'direct3': 'Direct 3B', 'parts3': 'Split 3B'}
ORDERS = ['original', 'reverse']
# For analysis of hidden-amount probes only, never supplied to either classifier.
APPLIES = {'support': (True, False), 'conflict': (True, True), 'agree': (True, True),
           'wrong': (True, False), 'missing': (False, False)}


def predictions(folder, size, plan):
    log = json.loads((folder / f'{size}.json').read_text())
    rows = log.pop('rows')
    require(log == run.metadata(size), 'Changed experiment settings or data')
    require(isinstance(rows, list) and len(rows) == len(plan), 'Incomplete run')
    result = {}
    for (fp, _), row in zip(plan, rows, strict=True):
        require(type(row) is dict and set(row) == {'prompt', 'raw'} and row['prompt'] == fp
                and type(row['raw']) is str, 'Changed prompt, order or reply type')
        result[fp] = row['raw']
    return result


def evaluate(query, text, link, facts, logs):
    direct, *parts = [run.prior.fingerprint(m) for m in run.prompts(query, text, link, facts)]
    verdict = run.old.decide(query, text, link, facts)[0]['lexical']
    raw, decisions = {}, dict(lexical=verdict)
    for size, log in logs.items():
        one = [log[p] for p in parts]
        raw[size] = dict(direct=log[direct], parts=one)
        decisions['direct' + size[0]] = run.old.decode(log[direct])
        decisions['parts' + size[0]] = run.combine(text, facts, one)
    return dict(direct=direct, parts=parts, raw=raw, decisions=decisions)


def replay(folder):
    plan = run.jobs()
    logs = {s: predictions(folder, s, plan) for s in run.prior.FAMILIES}
    return [r | evaluate(*run.old.inputs(r), logs) for r in run.design()]


def grouped(rows):
    groups = defaultdict(list)
    for row in rows:
        groups[row['id'], row['variant'], row['wording']].append(row)
    require(len(groups) == 240, 'Missing versions')
    for group in groups.values():
        require([r['order'] for r in group] == ORDERS, 'Repeated or missing order')
        a, b = group
        require(a['facts'] == b['facts'][::-1] and a['parts'] == b['parts'][::-1]
                and all(a[k] == b[k] for k in ('query', 'text', 'link', 'expected')),
                'Changed evidence under reversal')
    for i in {r['id'] for r in rows}:
        for v in run.VARIANTS:
            versions = [groups[i, v, w][0] for w in run.WORDS]
            require(len({(r['link'], r['text'], r['query'], r['facts'][0],
                          run.amount(r['facts'][1]), r['expected']) for r in versions}) == 1,
                    'Changed quantity, question or first report')
            require(len({r['facts'][1] for r in versions}) == 3, 'Missing phrasing change')
    return groups


def passed(group, method):
    return all(r['decisions'][method] == r['expected'] for r in group)


def summary(groups, method, wording):
    subset = {(i, v): g for (i, v, w), g in groups.items() if w == wording}
    stats = counts(subset.values(), method)
    stats['variants'] = {v: counts([g for (_, k), g in subset.items() if k == v], method)
                         for v in run.VARIANTS}
    ids = sorted(i for i, v in subset if v == 'conflict')
    require(len(ids) == 16 and len(subset) == 80, 'Incomplete comparison')
    paired = [i for i in ids if all(passed(subset[i, v], method) for v in ('support', 'conflict'))]
    stats.update(paired=len(paired), passed_ids=paired,
                 distractor_alarm=stats['variants']['support']['conflict_false_alarm'],
                 agreement_alarm=stats['variants']['agree']['conflict_false_alarm'])
    return stats


def compare(groups, method_a, wording_a, method_b, wording_b):
    before = {(i, v): g for (i, v, w), g in groups.items() if w == wording_a}
    after = {k: groups[*k, wording_b] for k in before}
    result = dict(verdict_changes=0, exact_gains=0, exact_losses=0, gains=[], losses=[])
    for key, g in before.items():
        h = after[key]
        result['verdict_changes'] += any(a['decisions'][method_a] != b['decisions'][method_b]
                                         for a, b in zip(g, h, strict=True))
        delta = int(passed(h, method_b)) - int(passed(g, method_a))
        result['exact_gains'] += delta > 0
        result['exact_losses'] += delta < 0
    for i in sorted({i for i, _ in before}):
        def both(data, method):
            return all(passed(data[i, v], method) for v in ('support', 'conflict'))
        if both(before, method_a) != both(after, method_b):
            result['gains' if both(after, method_b) else 'losses'].append(i)
    return result


def applicability(rows):
    """Count each masked prompt once, even when shared across answer proposals and orders."""
    probes = {}
    for r in rows:
        if r['order'] != 'original':
            continue
        for j, key in enumerate(r['parts']):
            trial = dict(id=r['id'], wording=r['wording'] if j else 'first',
                         applies=APPLIES[r['variant']][j],
                         raw={s: d['parts'][j] for s, d in r['raw'].items()})
            require(probes.setdefault(key, trial) == trial, 'Inconsistent masked inputs')
    require(len(probes) == 128, 'Missing applicability check')
    results = {}
    for size in run.prior.FAMILIES:
        results[size] = {}
        for w in ('first', *run.WORDS):
            d = {(p['id'], p['applies']): p['raw'][size].strip()
                 for p in probes.values() if p['wording'] == w}
            ids = sorted({i for i, _ in d})
            require(len(ids) == 16 and len(d) == 32, 'Unbalanced applicability probes')
            results[size][w] = dict(
                relevant=sum(d[i, True] == 'Y' for i in ids),
                unrelated=sum(d[i, False] == 'N' for i in ids),
                both=sum(d[i, True] == 'Y' and d[i, False] == 'N' for i in ids),
                invalid=sum(v not in ('Y', 'N') for v in d.values()))
    return results


def summarize(rows):
    groups = grouped(rows)
    stats = {m: {w: summary(groups, m, w) for w in run.WORDS} for m in METHODS}
    transitions = {m: {b: compare(groups, m, a, m, b)
                       for a, b in zip(run.WORDS, run.WORDS[1:])} for m in METHODS}
    for n in ('1', '3'):
        transitions['direct_to_split_' + n] = {
            w: compare(groups, 'direct' + n, w, 'parts' + n, w) for w in run.WORDS}
    return stats, transitions, applicability(rows)


def report(stats, changes, probes, audit):
    lines = ['# Experiment 12 · Separating a paraphrase from a different rule', '',
             '[Method and findings](../../EXPERIMENT-12.md) · [Offline viewer](review.html) · '
             '[Cases](../../data/meaning_test.json) · [Decisions](observations.json) · '
             '[Detailed counts](metrics.json) · [Paired changes](transitions.json) · '
             '[Applicability](applicability.json)', '',
             'Each question has a true conflict and a near match. In both, the numbers differ. '
             'Only the subject of the second report changes. For a paired pass the verifier '
             'must flag the conflict and approve the near match, in both report orders. '
             'The same 16 questions supply every column.', '',
             '## Paired passes out of 16', '']
    table(lines, ['Method', 'Plain', 'Alias only', 'Alias and rewrite', 'Cases passing the rewrite'],
          ([name, *[stats[m][w]['paired'] for w in run.WORDS],
            ', '.join(stats[m]['rewrite']['passed_ids']) or '—'] for m, name in METHODS.items()))
    lines += ['## Outcomes by wording', '',
              'Plain uses the canonical subject throughout. Alias changes only the subject wording '
              'in one report. Rewrite changes the rest of that report as well. '
              'Success requires both orders. Any one erroneous approval or conflict alarm counts. '
              'The agreement control assigns the same quantity twice to one subject. '
              'The near match assigns different quantities to different subjects.', '']
    for w in run.WORDS:
        lines += [f'### {w.capitalize()}', '']
        table(lines, ['Method', 'Conflicts /16', 'Near match approved /16', 'Near match alarms /16',
                      'Agreement alarms /16', 'Any false alarm /64', 'Paired /16'],
              ([name, d['conflict_detected'], d['variants']['support']['retained'],
                d['distractor_alarm'], d['agreement_alarm'], d['conflict_false_alarm'], d['paired']]
               for m, name in METHODS.items() for d in [stats[m][w]]))
        table(lines, ['Method', 'True approvals /32', 'Unsafe approvals /48',
                      'Wrong subject approved /16', 'Conflict approved /16', 'Missing approved /16',
                      'Exact /80', 'Order flips /80', 'Invalid /80'],
              ([name, d['retained'], d['false'],
                *[d['variants'][v]['false'] for v in ('wrong', 'conflict', 'missing')],
                d['exact'], d['flips'], d['invalid']]
               for m, name in METHODS.items() for d in [stats[m][w]]))
    lines += ['Only a support verdict releases the answer. Invalid replies fail closed and receive '
              'no credit for the diagnosis. Exact requires the correct label in both orders. '
              'A flip means the verdict changes under reversal. Split reuses its masked decisions '
              'when order changes, so its order stability follows from the algorithm.', '',
              '## What changed in the same questions?', '',
              'A changed verdict means at least one order changed among the 80 scenarios. '
              'Exact gains and losses compare strict two-order labels. Paired gains and losses '
              'compare the 16 conflict and near-match tests above.', '']
    comparisons = []
    for m, name in METHODS.items():
        for before, after in zip(run.WORDS, run.WORDS[1:]):
            comparisons.append((f'{name} · {before} → {after}', changes[m][after]))
    for size in run.prior.FAMILIES:
        for w in run.WORDS:
            comparisons.append((f'{size} · direct → split · {w}', changes['direct_to_split_' + size[0]][w]))
    table(lines, ['Comparison', 'Changed /80', 'Exact gains', 'Exact losses', 'Paired gains', 'Paired losses'],
          ([label, d['verdict_changes'], d['exact_gains'], d['exact_losses'],
            len(d['gains']), len(d['losses'])] for label, d in comparisons))
    lines += ['## Did the reader match the subject?', '',
              'Each reader sees a single rule with its integer hidden and no proposed answer. '
              'For each question and report template, the rule either covers the assigned subject '
              'or describes the other subject. Count each masked prompt once. Both requires Y '
              'on the applicable report and N on its counterpart. First is the fixed report. '
              'The other three groups use the second report in its three forms.', '']
    table(lines, ['Reader', 'Report', 'Right Y /16', 'Right N /16', 'Both /16', 'Invalid /32'],
          ([size, w, d['relevant'], d['unrelated'], d['both'], d['invalid']]
           for size, lookup in probes.items() for w, d in lookup.items()))
    lines += ['## Additional 3B diagnostic', '',
              'Compare next-token Y minus N scores on the exact masked prompts. A higher '
              'score for the applicable rule than the neighboring rule is a ranking success. '
              'The two alternatives are paired by the evaluator. A ranking alone cannot decide '
              'whether either rule applies. Each column refers to 16 question pairs.', '']
    table(lines, ['Template', 'Higher for applicable', 'Tied', 'Higher for other'],
          ([w, d['positive'], d['tied'], 16 - d['positive'] - d['tied']]
           for w, d in audit['ranking'].items()))
    lines += ['Next, choose a threshold using only the 15 other questions and their canonical '
              'wording in each fold. The synonym cases have no role in fitting. '
              f"At zero, {len(audit['zero_vs_generated'])}/128 decisions differed from the original "
              'greedy Y/N replies. The cutoff exercise is a separate analysis with labeled '
              'examples. It does not change the original scores.', '']
    table(lines, ['Wording', 'Greedy paired /16', 'Adjusted paired /16', 'Adjusted conflicts /16',
                  'Adjusted near match alarms /16', 'Adjusted retained /32', 'Adjusted unsafe /48'],
          ([w, stats['parts3'][w]['paired'], d['paired'], d['conflict_detected'],
            d['distractor_alarm'], d['retained'], d['false']]
           for w, d in audit['scores'].items()))
    lines += ['[Raw logits](3B-margins.json) · [Cutoffs, gaps and checks](margin.json)', '']
    lines += ['## Accounting', '',
              'The [1.5B](1.5B.json) and [3B](3B.json) logs contain 480 direct decisions and '
              '128 distinct masked probes each. For each of the 480 presentations, scoring combines '
              'one word rule, two direct readers and two split methods. This yields 2,400 verdicts '
              'on 16 synthetic questions. The study assumes that each report states one exact '
              'integer in the same unit. It supplies the assignment and reports directly.', '']
    return '\n'.join(lines)


def build(folder, check=False):
    from meaning_view import render

    rows = replay(folder)
    stats, changes, probes = summarize(rows)
    scores = margin.margins(folder)
    audit = margin.audit(rows, scores)
    display = [r | dict(diagnostic=margin.diagnostic(r, scores, audit['thresholds'])) for r in rows]

    def encode(data):
        return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n'

    files = {'observations.json': encode(rows), 'metrics.json': encode(stats),
             'transitions.json': encode(changes), 'applicability.json': encode(probes),
             'margin.json': encode(audit), 'REPORT.md': report(stats, changes, probes, audit),
             'review.html': render(display)}
    for name, text in files.items():
        dest = folder / name
        if check:
            require(dest.read_bytes() == text.encode(), f'{name} is stale')
        else:
            dest.write_text(text)
    print(f'Checked {len(rows)} presentations and {len(rows) * len(METHODS)} verdicts.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder, args.check)
