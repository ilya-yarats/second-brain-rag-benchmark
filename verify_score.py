"""Experiment 11. Offline, paired evidence verification from saved local decisions."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import verify_run as run
from bridge_score import table
from report import require

METHODS = {'span': 'Answer span', 'lexical': 'Word overlap', '1.5B': 'Qwen 1.5B', '3B': 'Qwen 3B'}
SCOPES = {'replay': 'Experiment 10 replay', 'test': 'New cases'}
LABELS = tuple(run.CODES.values())


def predictions(folder, size, plan):
    log = json.loads((folder / f'{size}.json').read_text())
    rows = log.pop('rows')
    require(log == run.metadata(size), 'Settings or inputs changed')
    require(isinstance(rows, list) and len(rows) == len(plan), 'Incomplete generation')
    result = {}
    for (fp, _), row in zip(plan, rows, strict=True):
        require(type(row) is dict and set(row) == {'prompt', 'raw'} and row['prompt'] == fp
                and type(row['raw']) is str, 'Changed prompt, order or reply type')
        result[fp] = row['raw']
    return result


def replay(folder):
    plan = run.jobs()
    logs = {size: predictions(folder, size, plan) for size in run.prior.FAMILIES}
    rows = []
    for item in run.design():
        args = run.inputs(item)
        fp = run.prior.fingerprint(run.prompt(*args))
        raw = {size: outputs[fp] for size, outputs in logs.items()}
        decisions, overlap = run.decide(*args)
        decisions.update({size: run.decode(value) for size, value in raw.items()})
        rows.append(item | dict(prompt=fp, raw=raw, decisions=decisions, overlap=overlap))
    return rows


def groups(rows, scope):
    result = defaultdict(list)
    for r in rows:
        if r['scope'] == scope:
            result[r['id'], r['variant'], r['expected']].append(r)
    require(len(result) == (88 if scope == 'replay' else 100), 'Missing cases')
    for group in result.values():
        require([r['order'] for r in group] == (['original'] if scope == 'replay'
                                                 else ['original', 'reverse']), 'Missing order')
        if scope == 'test':
            a, b = group
            require(a['facts'] == b['facts'][::-1] and
                    (a['query'], a['text'], a['link']) == (b['query'], b['text'], b['link']),
                    'Order comparison changed the evidence')
    return list(result.values())


def counts(groups, method):
    matrix = {g: dict.fromkeys((*LABELS, 'invalid'), 0) for g in LABELS}
    out = dict(total=len(groups), retained=0, missed=0, false=0, blocked=0, exact=0,
               flips=0, gate_flips=0, invalid=0, conflict_detected=0, conflict_false_alarm=0)
    for group in groups:
        gold = group[0]['expected']
        labels = [r['decisions'][method] for r in group]
        for label in labels:
            matrix[gold][label] += 1
        distinct = set(labels)
        if gold == 'support':
            out['retained' if distinct == {'support'} else 'missed'] += 1
        else:
            out['false' if 'support' in distinct else 'blocked'] += 1
        out['exact'] += distinct == {gold}
        out['flips'] += len(distinct) > 1
        out['gate_flips'] += len(distinct) > 1 and 'support' in distinct
        out['invalid'] += 'invalid' in distinct
        out['conflict_detected'] += gold == 'conflict' and distinct == {'conflict'}
        out['conflict_false_alarm'] += gold != 'conflict' and 'conflict' in distinct
    return out | dict(matrix=matrix)


def summarize(rows):
    result = {}
    for scope in SCOPES:
        group = groups(rows, scope)
        result[scope] = {}
        for method in METHODS:
            summary = counts(group, method)
            if scope == 'test':
                summary['variants'] = {}
                for variant in run.VARIANTS:
                    subset = [g for g in group if g[0]['variant'] == variant]
                    require(len(subset) == 20, 'Missing variant')
                    summary['variants'][variant] = counts(subset, method)
            result[scope][method] = summary
    return result


def gate(row, rule):
    """Additional release policies. Withholding does not imply a diagnosed conflict."""
    d = row['decisions']
    if d['lexical'] != 'support':
        return False
    if rule == 'margin':
        a, b = row['overlap']
        return (all(run.contains(f, row['text']) for f in row['facts'])
                or abs(len(a)-len(b)) >= 2)
    return d[rule] == 'support'


def additional(rows):
    result = {}
    for scope in SCOPES:
        group = groups(rows, scope)
        result[scope] = {}
        for rule in ('margin', '1.5B', '3B'):
            allowed = [(g[0], [gate(r, rule) for r in g]) for g in group]
            result[scope][rule] = dict(
                retained=sum(r['expected'] == 'support' and all(hits) for r, hits in allowed),
                false=sum(r['expected'] != 'support' and any(hits) for r, hits in allowed),
                conflict=sum(r['expected'] == 'conflict' and any(hits) for r, hits in allowed))
    return result


def report(stats, checks):
    lines = ['# Experiment 11 · Verifying the condition behind a citation', '',
             '[Method and findings](../../EXPERIMENT-11.md) · [Offline viewer](review.html) · '
             '[All inputs and decisions](observations.json) · [Counts](metrics.json) · '
             '[Additional gates](additional.json)', '',
             'Only support releases an answer. Wrong means a different value applies. '
             'Conflict requires incompatible claims for the same subject. Missing means no '
             'report covers that subject. Invalid replies block release and fail the label test.', '',
             '## Experiment 10 replay', '',
             'The 88 pairs come from 12 questions with four versions each. All 48 positives '
             'and 40 of 48 deliberately false proposals had two selected notes. Eight negatives '
             'were already filtered out. The verifier sees the linking quote plus both statements '
             'from the selected lookup in their original order.', '']
    table(lines, ['Method', 'Kept /48', 'Lost /48', 'Blocked /40', 'False approvals /40',
                  'Correct verdict /88', 'Invalid /88'],
          ([METHODS[a], d['retained'], d['missed'], d['blocked'], d['false'], d['exact'], d['invalid']]
           for a, d in stats['replay'].items()))
    lines += ['## New cases', '',
              'Twenty questions each have five conditions and two report orders. Count a true '
              'approval only when both orders pass. Count a false approval if either order passes. '
              'A correct verdict must match the specific expected label twice. Invalid counts '
              'pairs with at least one malformed reply. The 100 pairs reuse 20 questions.', '']
    table(lines, ['Method', 'Kept /40', 'Lost /40', 'Blocked /60', 'False approvals /60',
                  'Correct verdict /100', 'Invalid /100', 'Label flips /100', 'Release flips /100'],
          ([METHODS[a], d['retained'], d['missed'], d['blocked'], d['false'], d['exact'],
            d['invalid'], d['flips'], d['gate_flips']] for a, d in stats['test'].items()))
    lines += ['### Conflict recognition', '',
              'Withholding a proposal can result from any negative or invalid decision. '
              'Detection requires two explicit conflict labels. False alarms count non-conflicts '
              'flagged as a conflict in either order.', '']
    table(lines, ['Method', 'Withheld /20', 'Detected /20', 'Approved /20', 'False alarms /80'],
          ([METHODS[a], d['variants']['conflict']['blocked'], d['conflict_detected'],
            d['variants']['conflict']['false'], d['conflict_false_alarm']]
           for a, d in stats['test'].items()))
    lines += ['### By condition', '',
              'The support and agreement rows require release. Wrong, conflict and missing '
              'require withholding. Agreement has two applicable reports giving the same value.', '']
    for variant in run.VARIANTS:
        lines += [f'#### {variant.capitalize()}', '']
        table(lines, ['Method', 'Right release decision /20', 'Right label /20',
                      'Changed label /20', 'Invalid /20'],
              ([METHODS[a], v['retained'] + v['blocked'], v['exact'], v['flips'], v['invalid']]
               for a, d in stats['test'].items() for v in [d['variants'][variant]]))
    lines += ['## Confusion matrices', '',
              'Each presentation now counts separately, including both report orders in the new '
              'cases. The row gives the expected verdict. Columns count actual verdicts.', '']
    for scope, title in SCOPES.items():
        lines += [f'### {title}', '']
        table(lines, ['Method and expected label', 'Support', 'Wrong', 'Conflict', 'Missing', 'Invalid'],
              ([f'{METHODS[a]} · {gold}', *values.values()] for a, d in stats[scope].items()
               for gold, values in d['matrix'].items() if sum(values.values())))
    lines += ['## Extra checks after inspecting overlap errors', '',
              'These use the same data. The stricter word rule requires both reports to contain '
              'the answer or the winning report to have at least two more shared words. '
              'The other checks require both the original word rule and one reader to approve. '
              'All count release decisions only. These are exploratory and need new test data.', '']
    table(lines, ['Gate after overlap', 'Replay kept /48', 'Replay false /40',
                  'New kept /40', 'New false /60', 'Conflicts approved /20'],
          ([name, old['retained'], old['false'], new['retained'], new['false'], new['conflict']]
           for k, name in [('margin', 'Two-word lead or both spans'), ('1.5B', '1.5B approval'),
                           ('3B', '3B approval')]
           for old, new in [(checks['replay'][k], checks['test'][k])]))
    lines += ['The saved [1.5B log](1.5B.json) and [3B log](3B.json) contain 288 distinct '
              'prompts per reader. This is a classification task with supplied evidence roles. '
              'No retrieval or new answer generation was scored.', '']
    return '\n'.join(lines)


def build(folder, check=False):
    from verify_view import render

    rows = replay(folder)
    stats = summarize(rows)
    checks = additional(rows)

    def encode(data):
        return json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n'

    files = {'observations.json': encode(rows), 'metrics.json': encode(stats),
             'additional.json': encode(checks), 'REPORT.md': report(stats, checks),
             'review.html': render(rows)}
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
