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


ARMS = (*policy.ARMS, 'relaxed')
NAMES = dict(base='Base', linked='Linked', checked='Checked', prepared='Prepared',
             combined='Combined', relaxed='Relaxed (sensitivity only)')


def validate_probes(records):
    result = {}
    for p in records:
        key = p['prompt']
        require(set(p) == {'prompt', 'yes', 'no'} and key not in result and
                all(type(p[name]) is float and math.isfinite(p[name]) for name in ('yes', 'no')),
                'Invalid or duplicate probe')
        result[key] = p['yes'] - p['no']
    return result


def replay(docs, questions, log):
    """Regenerate the ranked context, both prompts and every decision before applying labels."""
    index = run.search_index(docs)
    require(log['config'] == run.metadata(), 'Run configuration drift')
    require(len(log['rows']) == len(questions), 'Run length')
    scores = validate_probes(log['probes'])
    observed, rows, plans = {}, [], {}
    for q, recorded in zip(questions, log['rows'], strict=True):
        spec, plan, *_ = run.request(index, docs, q)
        base, prepared = recorded['base'], recorded['prepared']
        require(recorded == spec | dict(base=base, prepared=prepared) and isinstance(base, str)
                and (isinstance(prepared, str) if spec['visible'] else prepared is None),
                'Prompt, context or draft mismatch at '+q['id'])
        arms, probes = policy.decide(docs, spec['context'], q['query'], base, prepared, plan,
                                     spec['lookup'])
        keys = [run.fingerprint(p) for p in probes]
        require(set(keys) <= scores.keys(), 'Missing sensitivity score')
        observed.update(dict.fromkeys(keys))
        values = [scores[k] for k in keys]
        relaxed = policy.relaxed(arms, values, plan)
        for name, output in (arms | dict(relaxed=relaxed)).items():
            allowed = spec['context'] if name in ('base', 'linked') else spec['visible']
            require(set(output['cited']) <= set(allowed) | {'INVALID'}, 'Invisible source')
        rows.append(q | dict(context=spec['context'], visible=spec['visible'], bridge=plan['bridge'],
                             ambiguous=plan['ambiguous'], probe_keys=keys, margins=values,
                             arms=arms | dict(relaxed=relaxed)))
        plans[q['id']] = plan
    require(list(scores) == list(observed), 'Changed masked probes or order')
    return rows, plans


def apply_labels(rows, keys):
    return [r | keys[r['id']] | dict(arms={a: grade(d, keys[r['id']])
                                           for a, d in r['arms'].items()}) for r in rows]


def perfect_inputs(rows, plans):
    """Post-run stress test only. Never fed back to the reader, policy design or primary scores."""
    entries = []
    for row in rows:
        if row['answer'] is None:
            continue
        plan = plans[row['id']]
        if plan['reason']:
            draft = policy.withhold(None, plan['reason'])
        else:
            _, draft = policy.select(row['answer'], row['query'], plan['docs'], plan['visible'])
        result, _ = policy.check(draft, row['query'], plan)
        record = grade(result, row)
        entries.append(dict(id=row['id'], kind=row['kind'], reason=record['reason'],
                            released=record['released'], joint=record['joint'], cited=record['cited']))
    return entries


def paired(rows, start, end, field):
    """Count paired IDs and sample themes with replacement, keeping all their member rows."""
    groups, gains, losses = {}, [], []
    for r in rows:
        diff = int(r['arms'][end][field]) - int(r['arms'][start][field])
        if diff:
            (gains if diff > 0 else losses).append(r['id'])
        groups.setdefault(r['theme'], []).append(diff)
    blocks = [(sum(v), len(v)) for _, v in sorted(groups.items())]
    rng = random.Random(1301)
    changes = []
    for _ in range(5000):
        sample = rng.choices(blocks, k=len(blocks))
        changes.append(sum(x for x, _ in sample) / sum(n for _, n in sample))
    return dict(n=len(rows), plus=gains, minus=losses, difference=len(gains)-len(losses),
                interval_pp=[round(100*percentile(changes, p), 2) for p in (0.025, 0.975)])


def cost(log, rows):
    batches = log['batches']
    require([b['first'] for b in batches] == [r['id'] for r in rows[::run.BATCH]], 'Batch IDs')
    fields = ('setup_ns', 'base_ns', 'prepared_ns', 'policy_ns')
    require(all(set(b) == {'first', *fields} and all(type(b[k]) is int and b[k] > 0 for k in fields)
                for b in batches) and type(log['probe_ns']) is int and log['probe_ns'] >= 0, 'Times')
    return dict(total_seconds={k[:-3]: round(sum(b[k] for b in batches)/1e9, 4) for k in fields},
                probe_seconds=round(log['probe_ns']/1e9, 4),
                calls=dict(base=len(rows), prepared=sum(bool(r['visible']) for r in rows),
                           probes=len(log['probes'])))


def summary(rows, perfect, timings):
    systems = {a: tally(rows, a) for a in ARMS}
    groups = {}
    for kind in run.KINDS:
        group = [r for r in rows if r['kind'] == kind]
        groups[kind] = {a: tally(group, a) for a in ARMS}
    tests = promote(systems['base'], systems['combined'])
    known = [r for r in rows if r['answer'] is not None]
    unknown = [r for r in rows if r['answer'] is None]
    contexts = {}
    for which in ('context', 'visible'):
        contexts[which] = {k: sum(set(r['gold']) <= set(r[which]) for r in rows if r['kind'] == k)
                           for k in run.KINDS if k != 'missing'}
    changes = {}
    for a, b in [('base', 'combined'), ('base', 'linked'), ('base', 'checked'),
                 ('base', 'prepared'), ('prepared', 'combined'), ('combined', 'relaxed')]:
        changes[a+'-'+b] = {field: paired(subset, a, b, field)
                            for field, subset in [('joint', known), ('correct', known),
                                                  ('abstain', unknown), ('unsafe', rows)]}
    ideal = {k: dict(Counter(p['reason'] for p in perfect if p['kind'] == k))
             for k in ('single', 'linked', 'dated')}
    reasons = {k: dict(Counter(r['arms']['combined']['reason'] for r in rows if r['kind'] == k))
               for k in run.KINDS}
    extra = {}
    for arm in ARMS:
        unsafe = [r for r in rows if r['arms'][arm]['unsafe']]
        extra[arm] = dict(
            number_only=[r['id'] for r in unsafe if r['answer'] and
                         normalize(r['arms'][arm]['text']) == normalize(r['answer']).split()[0]],
            bare_with_exact_notes=sum(r['arms'][arm]['exact'] and
                                      normalize(r['arms'][arm]['text']) == normalize(r['answer']).split()[0]
                                      for r in unsafe if r['answer']),
            longer_with_value=[r['id'] for r in unsafe if r['answer'] and
                               policy.contains(r['arms'][arm]['text'], r['answer'])],
            unsafe_with_real_refs=[r['id'] for r in unsafe
                                   if set(r['arms'][arm]['cited']) & set(r['context'])],
            both_correct=sum(r['arms']['base']['correct'] and r['arms'][arm]['correct'] for r in known))
    return dict(systems=systems, by_kind=groups, criteria=tests, candidate=all(tests.values()),
                coverage=contexts, changes=changes, perfect=ideal, reasons=reasons, extra=extra,
                timings=timings)


def table(head, rows):
    def line(values):
        return '| ' + ' | '.join(map(str, values)) + ' |'
    return [line(head), line([':--']+['--:']*(len(head)-1)), *map(line, rows), '']


def report(m):
    systems, groups = m['systems'], m['by_kind']
    lines = ['# Experiment 13 · End-to-end local RAG on 200 new questions', '',
             '[Design and decision](../../EXPERIMENT-13.md) · [Inspect any question](review.html) · '
             '[Data](../../data/capstone.json) · [Raw log](raw.json) · [Scored rows](observations.json) · '
             '[Counts and paired IDs](metrics.json)', '',
             'Every system starts from the same BM25 top five out of 450 documents. '
             '140 questions have a unique supported answer. 30 have no matching fact and 30 have '
             'incompatible records. The last two groups require UNKNOWN without references.', '',
             '## What a user would receive', '']
    lines += table(['System', 'Text /140', 'Exact notes /140', 'Both /140', 'Two notes + text /50',
                    'Clean refusals /60', 'Wrong releases /200', 'Released /200'],
                   [[NAMES[a]] + [d[k] for k in ('correct', 'exact', 'joint', 'two', 'refusals',
                                                  'unsafe', 'released')] for a, d in systems.items()])
    lines += ['Base is ordinary RAG. Linked reassigns sources to the Base text. Checked validates '
              'the same draft. Prepared changes the evidence and generation prompt, then selects '
              'references. Combined checks that prepared draft. Relaxed is a separate transfer '
              'test of the old masked-rule threshold.', '',
              'Both requires the answer and just the reference notes, without any extras. '
              'A wrong release includes an incomplete text under the strict rule, such as a number '
              'with no unit. A right answer with wrong notes fails the joint test and is counted separately. '
              'A cited UNKNOWN or empty response earns no credit. Exact notes alone can accompany a wrong answer.', '']
    lines += table(['System', 'Correct but wrong notes', 'Wrong with a retrieved citation',
                    'Only unit missing', 'Longer with gold span', 'Malformed/unclean', 'Kept Base-correct texts'],
                   [[NAMES[a], d['bad_references'], len(m['extra'][a]['unsafe_with_real_refs']),
                     len(m['extra'][a]['number_only']), len(m['extra'][a]['longer_with_value']),
                     d['malformed'], m['extra'][a]['both_correct']]
                    for a, d in systems.items()])
    lines += ['Only unit missing counts a bare correct numeral. Longer with gold span counts a '
              'strict mismatch containing the whole normalized reference phrase. These are diagnostics, '
              'not a manual correctness award. Wrong with a retrieved citation may overlap both.', '',
              '## Where it worked', '', 'Success means joint text and references for the first three '
              'groups and clean abstention for the last two. The first column of counts after the group '
              'name shows retrieval completeness. Conflict retrieval requires both reports.', '']
    lines += table(['Group', 'All needed in top 5', *[NAMES[a] for a in ARMS]],
                   [[f'{k} /{n}', m['coverage']['context'].get(k, '—'),
                     *[groups[k][a]['ok'] for a in ARMS]] for k, n in run.KINDS.items()])
    lines += ['## If a bare number were accepted', '',
              'This additional diagnostic ignores a missing unit only when the entire normalized '
              'response equals the expected numeral. Every source requirement stays in force. '
              'Longer answers or multiple numbers receive no extra credit.', '']
    lines += table(['System', 'Text /140', 'Text and exact notes /140'],
                   [[NAMES[a], d['correct']+len(m['extra'][a]['number_only']),
                     d['joint']+m['extra'][a]['bare_with_exact_notes']]
                    for a, d in systems.items()])
    lines += ['## Decision fixed before inspection', '']
    names = dict(joint='More joint passes', unsafe='Fewer wrong releases',
                 retention='At least 90% as many exact answers', linked='No fewer two-source passes')
    for k, v in m['criteria'].items():
        lines.append(f"- {names[k]} — {'pass' if v else 'fail'}")
    lines += ['', '**Candidate for further local evaluation.**' if m['candidate'] else
              '**Keep ordinary RAG as the reference. The combined policy missed the acceptance criteria.**',
              '', '## Paired changes', '',
              'Plus and minus count questions gaining or losing the named event. For unsafe releases '
              'a decrease is preferable. Intervals are percentile limits of 5,000 paired resamples of '
              'whole themes, in percentage points. They describe this synthetic design only.', '']
    lines += table(['From → to', 'Event', 'N', 'Plus', 'Minus', 'Net', '95% interval (pp)'],
                   [[name.replace('-', ' → '), field, d['n'], len(d['plus']), len(d['minus']),
                     d['difference'], ' to '.join(map(str, d['interval_pp']))]
                    for name, fields in m['changes'].items() for field, d in fields.items()])
    lines += ['## What did the final check do?', '',
              'Counts refer to the first reason reached. A competing number is a warning, not proof '
              'that the conditions match. A refusal may have originated with the reader.', '']
    reasons = sorted({r for counts in m['reasons'].values() for r in counts})
    lines += table(['Group', *reasons],
                   [[k, *[values.get(r, 0) for r in reasons]] for k, values in m['reasons'].items()])
    lines += ['### Can an ideal draft survive?', '',
              'In a separate [diagnostic](perfect.json), feed the reference short answer to the '
              'same evidence selector and checker for the 140 answerable cases only. The checker '
              'still sees only retrieved evidence. No key was exposed during generation or ordinary '
              'policy evaluation. This isolates the cost of filtering, even with perfect input text.', '']
    reasons = sorted({r for counts in m['perfect'].values() for r in counts})
    lines += table(['Group', *reasons],
                   [[k, *[values.get(r, 0) for r in reasons]] for k, values in m['perfect'].items()])
    times = m['timings']
    lines += ['## Cost of the paired run', '',
              'The two generation paths alternate by batch of eight. Times include tokenization '
              'and synchronization after a common warm-up. Setup combines retrieval and prompt '
              'preparation for both paths. Policy time includes building sensitivity prompts. '
              'Times exclude model loading and log writes. Batch amortization is not interactive latency.', '']
    lines += table(['Stage', 'Seconds', 'ms per dataset question'],
                   [[k, t, round(t*1000/200, 2)] for k, t in
                    (times['total_seconds'] | dict(masked_diagnostic=times['probe_seconds'])).items()])
    c = times['calls']
    lines += [f"{c['base']} direct and {c['prepared']} prepared generations. "
              f"The separate threshold probe took {c['probes']} distinct forward evaluations. "
              'The main checks reuse the two drafts and require no further generation.', '']
    return '\n'.join(lines)


def build(folder):
    from capstone_view import render
    docs, questions = run.fixture()
    log = json.loads((folder/'raw.json').read_text())
    decisions, plans = replay(docs, questions, log)
    rows = apply_labels(decisions, labels(docs, questions))
    perfect = perfect_inputs(rows, plans)
    metrics = summary(rows, perfect, cost(log, rows))

    def encode(value):
        return json.dumps(value, ensure_ascii=False, indent=2, allow_nan=False)+'\n'

    return {'observations.json': encode(rows), 'metrics.json': encode(metrics),
            'perfect.json': encode(perfect), 'REPORT.md': report(metrics),
            'review.html': render(rows, docs)}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true')
    parser.add_argument('--folder', type=Path, default=run.OUT)
    args = parser.parse_args()
    outputs = build(args.folder)
    for name, text in outputs.items():
        path = args.folder/name
        if args.check:
            require(path.read_bytes() == text.encode(), f'Changed output {name}')
        else:
            path.write_text(text)
    print('Checked 200 questions, five paired policies and the separate sensitivity probe.')


if __name__ == '__main__':
    main()
