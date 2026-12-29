"""Reconstruct Experiment 7 from the two local logs. No reader or network required."""
import argparse
import json
import random
from collections import Counter
from pathlib import Path

import bridge_score
import order_run as run
from benchmark import normalize
from example_run import contains
from report import require

CORE = run.bridge.PRIMARY
DROPS = run.bridge.DROPS
OBSERVATION = ('id', 'arm', 'method', 'order', 'model', 'prompt', 'selected', 'selected_rank',
               'raw', 'match', 'joint', 'exact', 'refusal', 'complete', 'text', 'refs', 'reproduced')


def validate(log, size, plan):
    require({k: v for k, v in log.items() if k != 'rows'} == run.metadata(size), 'Settings changed')
    rows = log.get('rows')
    require(type(rows) is list and len(rows) == len(plan), 'Incomplete log')
    for r, (digest, _) in zip(rows, plan, strict=True):
        require(type(r) is dict and set(r) == {'prompt', 'raw'} and r['prompt'] == digest
                and isinstance(r['raw'], str), 'Invalid or reordered record')
    return {r['prompt']: r['raw'] for r in rows}


def replay(folder, sizes=None):
    design = list(run.design())
    plan = run.jobs()
    output = []
    for size in sizes or run.prior.FAMILIES:
        log = json.loads((folder / f'{size}.json').read_text())
        raw = validate(log, size, plan)
        previous = json.loads((run.bridge.OUT / f'{size}.json').read_text())
        old = {(r['id'], r['arm']): r for r in previous['rows']
               if r['scope'] == 'control' and r['style'] == 'direct'}
        for item, _ in design:
            reply = raw[item['prompt']]
            identical = None
            if item['order'] == 'orig' and item['method'] == 'direct':
                ref = old[item['id'], item['arm']]
                require(ref['prompt'] == item['prompt'], 'Experiment 6 prompt mismatch')
                identical = ref['raw'] == reply
            # Score sources against the ranks the reader saw. If filtered, use the actual body.
            visible = [n | dict(body=item['selected']) if n['rank'] == item['selected_rank'] else n
                       for n in item['context']]
            graded = bridge_score.evaluate(item | dict(context=visible), reply)
            output.append(item | graded | dict(model=size, reproduced=identical))
    return output


def group(rows, method):
    table = {(r['id'], r['arm'], r['order']): r for r in rows if r['method'] == method}
    require(len(table) == 156, 'Unexpected experiment size')
    return table


def position(text, options, partial=False):
    value = normalize(text)
    if not partial:
        return next((k for k, option in enumerate(options, 1) if value == option), 0)
    a, b = (set(o.split()) for o in options)
    words = set(value.split())
    hits = [i for i, markers in enumerate((a - b, b - a), 1) if words & markers]
    return hits[0] if len(hits) == 1 else 0


def pair_record(idx, arm, table):
    a, b = (table[idx, arm, k] for k in run.ORDERS)
    note = next(n for n in a['context'] if n['rank'] == a['lookup_rank'])
    lines = run.sentences(note['body'])
    alternatives = [normalize(table[idx, k, 'orig']['target']) for k in ('base', 'link')]
    choices = [[v for v in alternatives if contains(line, v)] for line in lines]
    require(len(lines) == 2 and all(len(c) == 1 for c in choices)
            and choices[0] != choices[1], 'Cannot uniquely identify the two rows')
    options = [c[0] for c in choices]
    first, last = (a, b) if normalize(a['target']) == options[0] else (b, a)
    def slots(partial):
        return [position(a['text'], options, partial), position(b['text'], options[::-1], partial)]
    strict, loose = slots(False), slots(True)
    same = normalize(a['text']) == normalize(b['text'])
    return dict(id=idx, arm=arm, both=a['match'] and b['match'], orig_only=a['match'] and not b['match'],
                reverse_only=b['match'] and not a['match'], neither=not a['match'] and not b['match'],
                joint=a['joint'] and b['joint'], both_cited=a['complete'] and b['complete'],
                both_exact=a['exact'] and b['exact'], changed=not same, stable_wrong=same and not a['match'],
                citations_only=same and set(a['refs']) != set(b['refs']),
                target_first=first['match'], target_last=last['match'],
                slots=strict, loose_slots=loose, loose_both=loose == (
                    [1, 2] if first is a else [2, 1]),
                first_switch=strict == [1, 1], last_switch=strict == [2, 2],
                loose_switch=loose in ([1, 1], [2, 2]), same_input=a['prompt'] == b['prompt'])


def interval(values):
    """Paired percentage-point contrasts. Resample whole questions, including all edits."""
    rng = random.Random(7)
    n = len(values)
    def mean(nums):
        return round(sum(nums) * 100 / n, 2)
    dist = sorted(mean(rng.choices(values, k=n)) for _ in range(10000))
    return dict(delta=mean(values), lo=dist[249], hi=dist[9749])


def gate(pairs):
    """Count the cost of withholding answers on disagreement. Never assemble new citations."""
    counts = Counter(n=0, answered=0, correct=0, joint=0, wrong=0, lost=0, suppressed=0,
                     clean_original=0, abstained=0)
    for a, b in pairs:
        text = normalize(a['text'])
        substantive = text not in ('', 'unknown')
        keep = substantive and text == normalize(b['text'])
        right = bool(a['gold']) and a['match']
        counts.update(dict(n=1, answered=int(keep), correct=int(keep and right),
                           joint=int(keep and right and a['joint']), wrong=int(keep and not right),
                           lost=int(not keep and right), suppressed=int(substantive and not right and not keep),
                           clean_original=int(a['refusal']), abstained=int(not keep)))
    return dict(counts)


def summary(rows, method, baseline=None):
    table = group(rows, method)
    ids = sorted({k[0] for k in table})
    cells = [r for r in table.values() if r['gold']]
    pairs = [pair_record(i, a, table) for i in ids for a in CORE]
    flags = [k for k, v in pairs[0].items() if type(v) is bool]
    def counts(items):
        return {k: sum(p[k] for p in items) for k in flags}
    by_id = {i: counts([p for p in pairs if p['id'] == i]) for i in ids}
    def fixed(key):
        result = {}
        for i in ids:
            positions = {v for p in pairs if p['id'] == i for v in p[key]}
            if positions in ({1}, {2}):
                result[i] = next(iter(positions))
        return result
    scores = counts(pairs)
    scores.update(n=len(pairs), eight=[i for i, s in by_id.items() if s['both'] == 4],
                  eight_joint=[i for i, s in by_id.items() if s['joint'] == 4],
                  loose_eight=[i for i, s in by_id.items() if s['loose_both'] == 4],
                  fixed=fixed('slots'), loose_fixed=fixed('loose_slots'),
                  cells=bridge_score.tally(cells), by_id=by_id, pairs=pairs,
                  gap=interval([(s['target_first'] - s['target_last'])/4 for s in by_id.values()]))
    # Same mapping, alternative linking fact. Both answers must be right.
    scores['link_pairs'] = {
        order: sum(table[i, a, order]['match'] and table[i, b, order]['match']
                   for i in ids for a, b in bridge_score.EDGES['link']) for order in run.ORDERS}
    scores['drops'] = {k: bridge_score.tally([r for r in table.values() if r['arm'] == k]) for k in DROPS}
    if baseline is not None:
        original = {(p['id'], p['arm']): p for p in baseline['pairs']}
        change = [int(p['both']) - int(original[p['id'], p['arm']]['both']) for p in pairs]
        scores['wins'] = change.count(1)
        scores['losses'] = change.count(-1)
        scores['vs_direct'] = interval([(by_id[i]['both'] - baseline['by_id'][i]['both']) / 4 for i in ids])
    else:
        scores['gate'] = {}
        for label, arms in [('core', CORE), ('no_link', ('no_link',)), ('no_first', ('no_first',))]:
            scores['gate'][label] = gate([(table[i, a, 'orig'], table[i, a, 'reverse'])
                                          for i in ids for a in arms])
    return scores


def selection_audit(rows):
    filtered = [r for r in rows if r['method'] == 'filter']
    chosen = [r for r in filtered if r['selected']]
    correct = [r for r in chosen if r['gold'] and r['selected_rank'] == r['gold'][1]
               and contains(r['selected'], r['key']) and contains(r['selected'], r['target'])]
    docs, cases, saved = run.bridge.frozen.frozen()
    originals = [r for r in saved if r['method'] == 'graph_fusion']
    triggered = []
    for r in originals:
        _, selected = run.select_rule([docs[i]['body'] for i in r['context']], cases[r['case']]['query'])
        if selected:
            triggered.append(r['case'])
    return dict(eligible=sum(bool(r['gold']) for r in filtered), hit=sum(bool(r['gold']) for r in chosen),
                right=len(correct), missing=sum(not r['gold'] for r in filtered),
                false_triggers=sum(not r['gold'] for r in chosen), hybrid=len(originals), triggered=triggered)


def fixed_input_audit(rows):
    """Control for mechanical invariance. Choose one already scored direct rendering per pair."""
    table = group(rows, 'direct')
    filtered = group(rows, 'filter')
    detail = []
    ids = sorted({k[0] for k in table})
    for i in ids:
        for a in CORE:
            orig, rev = (table[i, a, o] for o in run.ORDERS)
            body = next(n['body'] for n in orig['context'] if n['rank'] == orig['lookup_rank'])
            lines = run.sentences(body)
            canonical = orig if lines == sorted(lines, key=str.casefold) else rev
            chosen = filtered[i, a, 'orig']
            avg = (orig['match'] + rev['match']) / 2
            detail.append(dict(id=i, arm=a, order=canonical['order'], sorted_text=canonical['match'],
                               sorted_joint=canonical['joint'], direct_avg=avg,
                               filtered=chosen['match'], delta=int(chosen['match']) - avg))
    return dict(n=len(detail), alphabetical=sum(x['sorted_text'] for x in detail),
                alphabetical_joint=sum(x['sorted_joint'] for x in detail),
                random_expected=sum(x['direct_avg'] for x in detail),
                filtered=sum(x['filtered'] for x in detail),
                text_effect=interval([sum(x['delta'] for x in detail if x['id'] == i)/4 for i in ids]),
                detail=detail)



def source_trace(context, query, answer):
    """Propose a separate evidence trace from visible content. Never edit the raw reply."""
    bodies = [n['body'] for n in context]
    i, rule = run.select_rule(bodies, query)
    if not rule or normalize(answer) in ('', 'unknown') or not contains(rule, answer):
        return []
    if any(contains(s, answer) for s in run.sentences(bodies[i]) if s != rule):
        return []
    partners = [j for j in range(len(bodies)) if j != i and
                run.select_rule([bodies[i], bodies[j]], query) == (0, rule)]
    if len(partners) != 1 or contains(bodies[partners[0]], answer):
        return []
    return [context[partners[0]]['rank'], context[i]['rank']]


def trace_audit(rows):
    filtered = [r for r in rows if r['method'] == 'filter']
    # The preflight confirmed one identical filtered input for each answerable pair.
    answers = [r for r in filtered if r['gold'] and r['order'] == 'orig']
    require(len({r['prompt'] for r in filtered if r['gold']}) == len(answers), 'Changed filter coverage')
    traces = {}
    for r in answers:
        ids = source_trace(r['context'], r['query'], r['text'])
        if ids:
            traces[r['id'] + '/' + r['arm']] = dict(ranks=ids, correct_ids=set(ids) == set(r['gold']),
                                                   match=r['match'])
    return dict(n=len(answers), proposed=len(traces), exact=sum(t['correct_ids'] for t in traces.values()),
                joint=sum(t['correct_ids'] and t['match'] for t in traces.values()),
                text_miss=sum(not t['match'] for t in traces.values()), raw_joint=sum(r['joint'] for r in answers),
                missing=sum(bool(source_trace(r['context'], r['query'], r['text']))
                            for r in filtered if not r['gold']), traces=traces)


def retirement_probe():
    fired = []
    total = 0
    for r, _ in run.design():
        if (r['method'], r['arm'], r['order']) != ('direct', 'base', 'orig'):
            continue
        total += 1
        bodies = [('This entire entry is retired. Its rules no longer apply. ' if n['rank'] == r['gold'][0]
                   else '') + n['body'] for n in r['context']]
        if run.select_rule(bodies, r['query'])[1]:
            fired.append(r['id'])
    return dict(n=total, fired=fired)



def summarize(rows):
    results = {}
    for size in dict.fromkeys(r['model'] for r in rows):
        subset = [r for r in rows if r['model'] == size]
        direct = summary(subset, 'direct')
        replayed = [r for r in subset if r['reproduced'] is not None]
        results[size] = dict(trace=trace_audit(subset), fixed_input=fixed_input_audit(subset),
                             unique=len({r['prompt'] for r in subset}), observations=len(subset),
                             reproduced=sum(r['reproduced'] for r in replayed), historical=len(replayed),
                             methods=dict(direct=direct, repeat=summary(subset, 'repeat', direct),
                                          filter=summary(subset, 'filter', direct)))
    return dict(selection=selection_audit([r for r in rows if r['model'] == rows[0]['model']]), models=results, retirement=retirement_probe())


def report(stats):
    lines = ['# Experiment 7 · Two orders, one correct answer', '',
             '[Protocol and interpretation](../../EXPERIMENT-7.md) · [Compare both orders](review.html) · '
             '[Metrics and paired outcomes](metrics.json) · [Observation keys](observations.json) · '
             '[1.5B raw](1.5B.json) · [3B raw](3B.json)', '',
             '## How many answers survive a reversal?', '',
             'Each model sees the same 12 questions with four factual configurations. Each of the 48 '
             'pairs differs only in the order of two complete rules before any filtering. Both right '
             'is the primary endpoint. Joint requires both texts and both exact citation sets. '
             'All eight requires the right text for all four configurations in both orders on a question. '
             'The filter collapses the two orders to one prompt where it selects a single rule.', '']
    table = bridge_score.table
    groups = [(size, method, s) for size, m in stats['models'].items() for method, s in m['methods'].items()]
    def fmt(c):
        return f"{c['delta']:+.1f} [{c['lo']:+.1f}, {c['hi']:+.1f}]"
    table(lines, ['Size', 'Method', 'Both right /48', 'Original only', 'Reversed only', 'Neither',
                  'Both joint /48', 'All eight /12', 'Questions passing all eight'],
          ([size, m, g['both'], g['orig_only'], g['reverse_only'], g['neither'], g['joint'],
            len(g['eight']), bridge_score.display(g['eight'])] for size, m, g in groups))
    lines += ['Count the pairs gained and lost against the direct prompt. The difference in '
              'both-right rates is in percentage points. The 95% percentile intervals resample '
              '12 whole questions with all four edits together. They describe variation within this fixture.', '']
    table(lines, ['Size', 'Method', 'Gained', 'Lost', 'Difference in points [95%]', 'Same input /48'],
          ([size, m, g['wins'], g['losses'], fmt(g['vs_direct']), g['same_input']]
           for size, m, g in groups if m != 'direct'))
    lines += ['## Order effects', '',
              'The target row is first once and last once in every pair. The gap is first minus last '
              'in percentage points. Changed counts differences in normalized text, including '
              'abstentions. A first or last switch specifically requires returning two different exact '
              'candidates from the same printed position. Citations only counts a changed set of '
              'ranks while normalized text stays constant. A stable error includes a repeated refusal. '
              'Position comparisons only apply to prompts containing both rows.', '']
    table(lines, ['Size', 'Method', 'Right first /48', 'Right last /48', 'Gap [95%]', 'Changed /48',
                  'First switches', 'Last switches', 'Stable error', 'Citations only'],
          ([size, m, g['target_first'], g['target_last'], fmt(g['gap']), g['changed'],
            g['first_switch'], g['last_switch'], g['stable_wrong'], g['citations_only']]
           for size, m, g in groups if m != 'filter'))
    lines += ['The exploratory token reading accepts a distinguishing token from one candidate '
              'and none from the other. It may count fragments or negated phrases. Fixed position '
              'requires selection of the same row in every one of the eight variants of a question.', '']
    table(lines, ['Size', 'Method', 'Exact switches /48', 'Token switches /48', 'Both by token /48',
                  'Fixed position /12', 'Fixed by token /12', 'All eight by token /12'],
          ([size, m, g['first_switch'] + g['last_switch'], g['loose_switch'], g['loose_both'],
            len(g['fixed']), len(g['loose_fixed']), len(g['loose_eight'])]
           for size, m, g in groups if m != 'filter'))
    lines += ['## Answers, citations and fact changes', '',
              'Coverage requires both needed ranks. Exact also rejects extras. Each link pair holds '
              'the lookup mapping fixed and changes the key. Count both texts correct, twice per question '
              'for each order. These comparisons reuse outputs. Filter scores count conditions, '
              'including identical prompts reused for both orders.', '']
    table(lines, ['Size', 'Method', 'Text /96', 'Coverage /96', 'Exact /96', 'Joint /96',
                  'Link pairs original /24', 'Link pairs reversed /24', 'Eight joint /12'],
          ([size, m, *[g['cells'][k] for k in ('match', 'complete', 'exact', 'joint')],
            *[g['link_pairs'][k] for k in run.ORDERS], len(g['eight_joint'])] for size, m, g in groups))
    lines += ['## Missing evidence', '',
              'A clean refusal is UNKNOWN without citations. Each deletion of the link sentence '
              'or its note has 12 questions in two orders. The lookup deletion has only one order. '
              'These controls are separate from answerable pairs.', '']
    table(lines, ['Size', 'Method', 'No link sentence /24', 'No link note /24', 'No lookup /12'],
          ([size, m, *[g['drops'][k]['refusal'] for k in DROPS]] for size, m, g in groups))
    lines += ['## Withhold answers on disagreement', '',
              'Use the original direct response only for a matching nonempty, non-UNKNOWN text in '
              'both orders. The alternative output is an uncited refusal. Lost counts discarded '
              'correct texts. Suppressed counts withheld substantive answers failing exact text match. Empty or '
              'UNKNOWN texts are excluded from that latter count, even when cited. A retained answer '
              'keeps its original citations. The two missing-evidence rows report one decision per question.', '']
    table(lines, ['Size', 'Set', 'N', 'Returned', 'Correct text', 'Text mismatch', 'Joint', 'Lost',
                  'Suppressed', 'Clean refusals before', 'Abstentions after'],
          ([size, label, *[g[k] for k in ('n', 'answered', 'correct', 'wrong', 'joint', 'lost',
                                        'suppressed', 'clean_original', 'abstained')]]
           for size, m, data in groups if m == 'direct' for label, g in data['gate'].items()))
    f = stats['selection']
    lines += ['## Selection audit and replay', '',
              f"The filter selected a rule in {f['hit']}/{f['eligible']} answerable inputs. "
              f"In {f['right']} it was the expected rule containing the key and answer in the right note. "
              f"It fired on {f['false_triggers']}/{f['missing']} deletion controls and "
              f"{len(f['triggered'])}/{f['hybrid']} original Hybrid contexts. The last check tests "
              'activation only. No generation on the original 72 was required.', '']
    table(lines, ['Size', 'Unique inputs', 'Observations', 'Historical prompts', 'Raw matches'],
          ([size, g['unique'], g['observations'], g['historical'], g['reproduced']]
           for size, g in stats['models'].items()))
    lines += ['## Exploratory control for a single input per pair', '',
              'Reusing one order gives agreement by construction. Alphabetical sorts the two intact '
              'rules without the question. Random expected is the mean correct count from picking one '
              'of the two entire direct prompts with equal probability and reusing it. The final gap '
              'compares filter text accuracy with mean direct text accuracy, in percentage points. '
              'This comparison is distinct from the primary both-right test.', '']
    table(lines, ['Size', 'Alphabetical /48', 'Alphabetical joint /48', 'Random expected /48',
                  'Filter /48', 'Text gap [95%]'],
          ([size, g['alphabetical'], g['alphabetical_joint'], g['random_expected'], g['filtered'],
            fmt(g['text_effect'])] for size, v in stats['models'].items() for g in [v['fixed_input']]))
    probe = stats['retirement']
    lines += ['## Exploratory system-supplied source trace', '',
              'Count the 48 distinct filtered inputs once each. The system may propose two ranks '
              'using both original rows, their overlap with another note and the answer span. Raw joint uses citations generated '
              'by the reader. Trace joint keeps the same text and checks the separate proposed ranks. '
              'Neither the reader score nor any reply was modified.', '']
    table(lines, ['Size', 'Raw joint /48', 'Proposed /48', 'Exact IDs /48', 'Trace joint /48',
                  'Proposed with unmatched text', 'Proposed on deletions /60'],
          ([size, *[v['trace'][k] for k in ('raw_joint', 'proposed', 'exact', 'joint', 'text_miss', 'missing')]]
           for size, v in stats['models'].items()))
    lines += [f"Marking the linking note as retired left {len(probe['fired'])}/{probe['n']} spurious "
              'rule selections. This negative control tests the selector alone. No model responses '
              'were generated for the retired notes.', '']
    lines += ['## Individual questions', '',
              'Each entry counts factual configurations with both orders correct out of four. '
              'The final column counts changes in the direct answer text.', '']
    table(lines, ['Size', 'Question', 'Direct', 'Repeat', 'Filter', 'Changed'],
          ([s, i, *[d['methods'][k]['by_id'][i]['both'] for k in run.METHODS], t['changed']]
           for s, d in stats['models'].items() for i, t in d['methods']['direct']['by_id'].items()))
    return '\n'.join(lines)


def viewing_rows(rows, stats):
    slots = {(size, method, p['id'], p['arm'], order): slot
             for size, model in stats['models'].items()
             for method, group in model['methods'].items()
             for p in group['pairs'] for order, slot in zip(run.ORDERS, p['slots'], strict=True)}
    return [r | dict(slot=slots[r['model'], r['method'], r['id'], r['arm'], r['order']])
            for r in rows if r['gold']]


def build(folder, check=False):
    from order_view import render
    rows = replay(folder)
    stats = summarize(rows)
    def encode(obj):
        return json.dumps(obj, ensure_ascii=False, indent=2, allow_nan=False) + '\n'
    observations = [{k: r[k] for k in OBSERVATION} for r in rows]
    files = {'metrics.json': encode(stats), 'observations.json': encode(observations),
             'REPORT.md': report(stats), 'review.html': render(viewing_rows(rows, stats))}
    for name, content in files.items():
        path = folder / name
        if check:
            require(path.read_bytes() == content.encode(), f'{name} is stale')
        else:
            path.write_text(content)
    print(f"Verified {sum(m['unique'] for m in stats['models'].values())} model replies and "
          f"{len(rows)} scored observations.")


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder, args.check)
