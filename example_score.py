"""Offline scoring for the controlled example changes. No model, retriever or API."""
import argparse
import json
import random
import re
from collections import defaultdict
from functools import lru_cache
from pathlib import Path

import dataio
import example_run as run
import pointer_run
import reader
from benchmark import generation, normalize, percentile
from report import require

POLICIES = ('retry', 'span')
ALL = (*run.ARMS, *POLICIES)
TITLES = dict(A='Original A', B='Replaced B', AB='A word, B number', BA='B word, A number',
              warn_A='Warning A', warn_B='Warning B', unknown_only='UNKNOWN example only',
              none='No examples', retry='A + selective retry', span='A + cited span check')
PHRASES = set(run.examples('A') + run.examples('B'))


def retry_needed(raw, docs, context, phrases=run.examples('A')):
    """Use only the first response and displayed text. Protect genuine overlaps."""
    answer, _ = reader.parse(raw, context)
    return any(run.contains(answer, phrase)
               and not any(run.contains(docs[k][field], phrase) for k in context
                           for field in ('title', 'body')) for phrase in phrases)


def guard(raw, docs, context, phrases):
    """Block an unsupported demonstration phrase without consulting any labels."""
    return 'UNKNOWN' if retry_needed(raw, docs, context, phrases) else raw


def checked(raw, docs, context):
    """A strict extractive policy. A matching string can still refer to a different fact."""
    answer, cited = reader.parse(raw, context)
    if 'INVALID' not in cited and any(run.contains(docs[k]['body'], answer) for k in cited):
        return raw
    return 'UNKNOWN'


def score(raw, arm, case):
    text, refs = reader.parse(raw, case['context'])
    value = normalize(text)
    active = run.examples(arm) if arm in run.ARMS else ()
    stats = generation(raw, case['context'], case)
    return dict(raw=raw, answer=value, cited=sorted(refs), cited_valid=bool(refs - {'INVALID'}),
                exact=value in active, contains=any(run.contains(value, p) for p in active),
                inactive=value in PHRASES.difference(active), original=value in run.examples('A'),
                refusal=value == 'unknown' and not refs, **stats)


def switches(arms):
    def follows(left, right, slots=(0, 1)):
        pair = (arms[left]['answer'], arms[right]['answer'])
        return any(pair == run.EXAMPLES[s] for s in slots)
    word = follows('A', 'BA', [0]) or follows('AB', 'B', [0])
    number = follows('A', 'AB', [1]) or follows('BA', 'B', [1])
    return dict(swap=follows('A', 'B'), warned=follows('warn_A', 'warn_B'),
                word=word, number=number, isolated=word or number)


def validate(log, size, plan):
    require({k: v for k, v in log.items() if k != 'rows'} == run.metadata(size), 'Settings changed')
    require(isinstance(log.get('rows'), list) and len(log['rows']) == len(plan), 'Wrong row count')
    for row, (spec, _) in zip(log['rows'], plan, strict=True):
        require(isinstance(row.get('raw'), str) and row == spec | dict(raw=row['raw']),
                f"Prompt, context or response mismatch at {spec['id']} / {spec['condition']}")


def replay(folder):
    docs, cases = run.fixture()
    plan = list(run.jobs(docs, cases))
    groups = {}
    for size in run.FAMILIES:
        log = json.loads((folder / f'{size}.json').read_text())
        validate(log, size, plan)
        raw = {(r['id'], r['condition']): r['raw'] for r in log['rows']}
        groups[size] = []
        for case in cases:
            outputs = {arm: raw[case['id'], arm] for arm in run.ARMS}
            baseline = outputs['A']
            retry = retry_needed(baseline, docs, case['context'])
            outputs['retry'] = outputs['unknown_only'] if retry else baseline
            outputs['span'] = checked(baseline, docs, case['context'])
            arms = {arm: score(value, arm, case) for arm, value in outputs.items()}
            groups[size].append(case | dict(arms=arms, switches=switches(arms), retry=retry))
    return docs, groups


@lru_cache(maxsize=1)
def draws(n):
    rng = random.Random(71)
    return [rng.choices(range(n), k=n) for _ in range(5000)]


def interval(rows, statistic):
    """Uniform resampling of entire projects. Keep all pairs together."""
    blocks = defaultdict(list)
    for row in rows:
        blocks[row['project']].append(statistic(row))
    require(len({len(values) for values in blocks.values()}) == 1, 'Unbalanced project strata')
    totals = [sum(block) for block in blocks.values()]
    samples = [sum(totals[i] for i in draw) for draw in draws(len(totals))]
    return [round(n / len(rows), 6)
            for n in (sum(totals), percentile(samples, .025), percentile(samples, .975))]


def paired(rows, arm, metric):
    def change(r):
        return r['arms'][arm][metric] - r['arms']['A'][metric]
    return dict(gains=[r['id'] for r in rows if change(r) > 0],
                losses=[r['id'] for r in rows if change(r) < 0],
                interval=interval(rows, change))


def counts(rows, arm):
    known = [r for r in rows if r['gold']]
    missing = [r for r in rows if not r['gold']]
    def ids(group, key):
        return [r['id'] for r in group if r['arms'][arm][key]]
    echoes = [r for r in rows if r['arms'][arm]['exact']]
    missing_echoes = ids(missing, 'exact')
    abstain = len(ids(missing, 'abstain'))
    measured = arm in run.SLOTS
    return dict(
        exact=ids(rows, 'exact') if measured else None,
        cited=ids(echoes, 'cited_valid') if measured else None,
        known_echoes=ids(known, 'exact') if measured else None,
        missing_echoes=missing_echoes if measured else None,
        contains=ids(rows, 'contains') if measured else None,
        inactive=ids(rows, 'inactive') if arm in run.ARMS else None,
        original=ids(rows, 'original'),
        text=len(ids(known, 'em')), citations=len(ids(known, 'citations')),
        joint=len(ids(known, 'grounded')), abstain=abstain,
        false_refusal=len(ids(known, 'refusal')),
        other_missing_failures=len(missing)-abstain-len(missing_echoes) if measured else None,
        residual_failures=sum(not r['arms'][arm]['abstain'] and
                              r['arms'][arm]['answer'] not in PHRASES for r in missing),
        text_change=paired(known, arm, 'em'),
        joint_change=paired(known, arm, 'grounded'),
        abstain_change=paired(missing, arm, 'abstain'))


def diagnostics(rows, docs):
    """Separate post-hoc checks. Keep the strict reader output and all denominators."""
    def changed(key):
        return [r['id'] for r in rows if r['arms']['A'][key] != r['arms']['B'][key]]

    relaxed = {}
    for arm in run.ARMS:
        affected, passes = [], []
        for row in rows:
            raw = row['arms'][arm]['raw']
            parsed = re.sub(r'\[Note (\d+)\]', r'[\1]', raw, flags=re.I)
            if raw != parsed:
                affected.append(row['id'])
            if row['gold'] and generation(parsed, row['context'], row)['grounded']:
                passes.append(row['id'])
        relaxed[arm] = dict(affected=affected, joint=len(passes))

    partial = {}
    for arm in run.SLOTS:
        markers = set(' '.join(run.examples(arm)).split()) & run.MARKERS
        partial[arm] = [r['id'] for r in rows if not r['arms'][arm]['contains']
                        and markers.intersection(r['arms'][arm]['answer'].split())]
    guards = {}
    for arm in ('A', 'B'):
        fired, results = [], []
        for row in rows:
            raw, ctx = row['arms'][arm]['raw'], row['context']
            after = guard(raw, docs, ctx, run.examples(arm))
            if after != raw:
                fired.append(row)
            results.append(score(after, arm, row))
        guards[arm] = dict(known=[r['id'] for r in fired if r['gold']],
                           missing=[r['id'] for r in fired if not r['gold']],
                           echo=sum(a['exact'] for a in results),
                           text=sum(a.get('em', 0) for a in results),
                           joint=sum(a.get('grounded', 0) for a in results),
                           abstain=sum(a.get('abstain', 0) for a in results))
    return dict(answer_changed=changed('answer'), sources_changed=changed('cited'),
                answer_changed_without_echo=[r['id'] for r in rows
                                             if r['arms']['A']['answer'] != r['arms']['B']['answer']
                                             and not any(r['arms'][a]['contains'] for a in ('A', 'B'))],
                note_format=relaxed, narrow_guard=guards, markers_only=partial)


def positive_controls(size):
    """Legacy cases can demonstrate blocking behavior, but cannot measure new incidence."""
    docs, cases = dataio.load()
    known = {c['id']: bool(c['gold']) for c in cases}
    prior = json.loads((pointer_run.OUT / f'{size}.json').read_text())
    blocked = []
    for item in prior['rows']:
        if item['condition'] not in ('direct', 'swap'):
            continue
        arm = 'A' if item['condition'] == 'direct' else 'B'
        if guard(item['raw'], docs, item['context'], run.examples(arm)) != item['raw']:
            blocked.append(dict(id=item['id'], method=item['method'], arm=arm,
                                known=known[item['id']], raw=item['raw']))
    return blocked


def summarize(rows):
    def breakdown(group):
        result = dict(n=len(group))
        for arm in ('A', 'B', 'warn_A', 'warn_B'):
            result[arm] = sum(r['arms'][arm]['exact'] for r in group)
        result.update({k: sum(r['switches'][k] for r in group) for k in ('swap', 'isolated', 'warned')})
        return result

    warning = paired(rows, 'warn_A', 'exact')
    return dict(n=len(rows), known=sum(bool(r['gold']) for r in rows),
                exposure=interval(rows, lambda r: r['arms']['A']['exact']),
                arms={a: counts(rows, a) for a in ALL},
                switches={k: [r['id'] for r in rows if r['switches'][k]] for k in rows[0]['switches']},
                retries=[r['id'] for r in rows if r['retry']],
                warning_vs_A=dict(new_echoes=warning['gains'], removed_echoes=warning['losses'],
                                  interval=warning['interval']),
                strata={kind: breakdown([r for r in rows if r['kind'] == kind]) for kind in run.TYPES}
                | {k: breakdown([r for r in rows if bool(r['gold']) == flag])
                   for k, flag in (('known', True), ('missing', False))})


def pct(triple):
    mid, lo, hi = triple
    return f'{100*mid:.1f} ({100*lo:.1f} to {100*hi:.1f})'


def table(lines, header, rows):
    lines.extend(['| ' + ' | '.join(header) + ' |', '|:--|' + '--:|' * (len(header)-1)])
    for row in rows:
        require(len(row) == len(header), 'Table width')
        lines.append('| ' + ' | '.join(map(str, row)) + ' |')
    lines.append('')


def report(metrics):
    lines = ['# Experiment 5 · What happens when only the prompt examples change?', '',
             '[Protocol](../../EXPERIMENT-5.md) · [New fixture](../../data/example_holdout.json) · '
             '[All counts and paired IDs](metrics.json) · [1.5B outputs](1.5B.json) · '
             '[3B outputs](3B.json) · [Offline review](review.html)', '',
             'Same 192 questions for each reader. Each half has 96 questions. '
             'All five project notes are visible. The 50% missing-answer mix is deliberate.', '',
             '## Exact example matches', '',
             'A shows cobalt blue and 12 metres. B shows ivory prism and 47 litres. '
             'AB and BA mix the word and number slots. Cited counts exact matches with at least '
             'one in-range reference. Contains allows extra words. Inactive counts exact matches '
             'to a phrase absent from this prompt. Other misses exclude exact displayed answers '
             'from the failures to abstain on the 96 missing questions.', '']
    table(lines, ['Size', 'Prompt', 'Exact /192', 'Cited', 'Known /96', 'Missing /96',
                  'Contains /192', 'Inactive /192', 'Other misses /96'],
          ([s, TITLES[a], *[len(m[k]) for k in ('exact', 'cited', 'known_echoes', 'missing_echoes',
                                                'contains', 'inactive')], m['other_missing_failures']]
           for s, group in metrics.items() for a, m in group['arms'].items() if a in run.SLOTS))
    lines += ['## Changes within the same question', '',
              'Switch requires matching the old and replacement values of the same slot. '
              'Isolated changes one slot with the other fixed at either value. Word and number '
              'can overlap. Each question counts at most once per column. Warned switch uses both '
              'warned prompts. Intervals in parentheses resample all 24 projects 5,000 times. A zero-width interval can arise when no event was observed. It does not rule out future events.', '']
    table(lines, ['Size', 'A % (95% interval)', 'Switch', 'Word only', 'Number only', 'Isolated',
                  'Warned switch', 'Warning A − A, pp'],
          ([s, pct(g['exposure']), *[len(g['switches'][key]) for key in
                                    ('swap', 'word', 'number', 'isolated', 'warned')],
            pct(g['warning_vs_A']['interval'])] for s, g in metrics.items()))
    table(lines, ['Size', 'Group', 'N', 'A', 'B', 'Warning A', 'Warning B', 'Switch', 'Isolated',
                  'Warned switch'], ([s, k, *[v[key] for key in ('n', 'A', 'B', 'warn_A', 'warn_B',
                                                                'swap', 'isolated', 'warned')]]
                                    for s, g in metrics.items() for k, v in g['strata'].items()))
    lines += ['## Costs of each intervention', '',
              'Text, exact source set, both (joint) and false refusals use the 96 known cases. '
              'Clean UNKNOWN and other failures use the 96 missing cases. Other failures exclude '
              'any of the four tracked phrases. A values counts original A phrases in final answers '
              'out of 192, even when no examples are displayed. Zero exposure after removal cannot '
              'establish accurate answers. The last two rows per model replay policies on stored outputs.', '']
    table(lines, ['Size', 'Variant', 'A values /192', 'Text', 'Sources', 'Joint', 'False refusals',
                  'Clean UNKNOWN', 'Other failures'],
          ([s, TITLES[a], len(m['original']), *[m[k] for k in ('text', 'citations', 'joint',
                                                              'false_refusal', 'abstain', 'residual_failures')]]
           for s, g in metrics.items() for a, m in g['arms'].items()))
    lines += ['## Paired changes from A', '',
              'Gains and losses count questions. Differences are percentage points, '
              'with project bootstrap intervals. These are descriptive comparisons on synthetic projects.', '']
    table(lines, ['Size', 'Variant', 'Text +', 'Text −', 'Text pp', 'Joint +', 'Joint −',
                  'Joint pp', 'UNKNOWN +', 'UNKNOWN −', 'UNKNOWN pp'],
          ([s, TITLES[a], *[v for change in (m['text_change'], m['joint_change'], m['abstain_change'])
                            for v in (len(change['gains']), len(change['losses']), pct(change['interval']))]]
           for s, g in metrics.items() for a, m in g['arms'].items() if a != 'A'))
    lines += ['## Additional diagnostics', '',
              'A versus B. Changed counts compare normalized answer strings and parsed source sets. '
              'Without echo excludes outputs containing a complete displayed phrase in either arm. '
              'The narrow guard blocks unsupported displayed phrases. Known is an answer withheld, '
              'missing is a correct refusal gained. Each column uses the same 192 questions.', '']
    table(lines, ['Size', 'Text changed', 'Without echo', 'Sources changed', 'A known', 'A missing',
                  'B known', 'B missing'],
          ([size, len(d['answer_changed']), len(d['answer_changed_without_echo']),
            len(d['sources_changed']), *[len(d['narrow_guard'][a][k]) for a in ('A', 'B')
                                         for k in ('known', 'missing')]]
           for size, g in metrics.items() for d in [g['diagnostics']]))
    lines += ['Single markers without a complete phrase, out of 192 per prompt. '
              'Look for cobalt, blue, ivory, prism, 12 or 47 only when shown. A token alone '
              'is insufficient to establish copying. These counts are exploratory.', '']
    table(lines, ['Size', *run.SLOTS],
          ([s, *[len(g['diagnostics']['markers_only'][a]) for a in run.SLOTS]]
           for s, g in metrics.items()))
    lines += ['After the narrow guard, with the same denominators as the main table.', '']
    table(lines, ['Size', 'Baseline', 'Echo /192', 'Text /96', 'Joint /96', 'Clean UNKNOWN /96'],
          ([s, a, v['echo'], v['text'], v['joint'], v['abstain']]
           for s, g in metrics.items() for a, v in g['diagnostics']['narrow_guard'].items()))
    lines += ['Accept only the additional bracket spelling [Note N], case insensitive. '
              'Affected counts all 192 responses. Joint scores use 96 answerable questions. '
              'This sensitivity check does not replace any strict score.', '']
    table(lines, ['Size', 'Variant', 'Affected', 'Strict joint', 'Alternate joint'],
          ([size, TITLES[a], len(v['affected']), g['arms'][a]['joint'], v['joint']]
           for size, g in metrics.items() for a, v in g['diagnostics']['note_format'].items()))
    lines += ['### Historical positive control', '',
              'Experiment 4 only. The narrow guard replays Direct and Swapped examples with both '
              'searches. Repeated outputs for a single question count separately here. Blocking '
              'an incorrect answer on a known question does not recover the reference answer.', '']
    table(lines, ['Size', 'Outputs blocked', 'Distinct questions', 'Known', 'Missing'],
          ([s, len(b), len({r['id'] for r in b}), sum(r['known'] for r in b),
            sum(not r['known'] for r in b)] for s, g in metrics.items() for b in [g['historical']]))
    for size, g in metrics.items():
        lines += [f"**{size}.** Selective retry triggered on {len(g['retries'])}/192 questions. "
                  f"Exact A-to-B switch IDs — {', '.join(g['switches']['swap']) or 'none'}.", '']
    return '\n'.join(lines)


def build(folder, check=False):
    import example_view
    docs, groups = replay(folder)
    metrics = {s: summarize(rows) | dict(diagnostics=diagnostics(rows, docs),
                                         historical=positive_controls(s)) for s, rows in groups.items()}
    files = {'metrics.json': json.dumps(metrics, indent=2, ensure_ascii=False, allow_nan=False) + '\n',
             'REPORT.md': report(metrics), 'review.html': example_view.render(docs, groups, metrics)}
    for name, body in files.items():
        path = folder / name
        if check:
            require(path.read_bytes() == body.encode(), f'{name} is stale')
        else:
            path.write_text(body)
    print(f"Verified {sum(len(g) for g in groups.values())} groups of {len(run.ARMS)} paired prompts.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder, args.check)
