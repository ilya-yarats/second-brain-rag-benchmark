"""Replay the two-source interventions without model weights or a network."""
import argparse
import json
import re
from collections import defaultdict
from pathlib import Path

import bridge_run as run
from benchmark import normalize
from citation_score import unique_object
from example_run import contains
from report import cell, require

CHANGES = ('link', 'map')
EDGES = {'link': (('base', 'link'), ('map', 'both')),
         'map': (('base', 'map'), ('link', 'both'))}
ROLES = {'link', 'link_source', 'answer', 'fact_source'}


def parse(raw, style, unwrap=False):
    if style == 'direct':
        return re.sub(r'\[\d+\]', '', raw).strip(), [int(n) for n in re.findall(r'\[(\d+)\]', raw)], ''
    if raw.strip() == 'UNKNOWN':
        return 'UNKNOWN', [], ''
    if unwrap:
        fence = re.fullmatch(r'```(?:json)?[ \t]*\r?\n(.+?)\r?\n```', raw.strip(), re.S | re.I)
        if fence:
            raw = fence[1]
    obj = json.loads(raw, object_pairs_hook=unique_object)
    if unwrap and type(obj) is list and len(obj) == 1:
        obj = obj[0]
    require(type(obj) is dict and set(obj) == ROLES, 'Expected four fields')
    for key in ('answer', 'link'):
        require(isinstance(obj[key], str) and normalize(obj[key]) and not re.search(r'\[\d+\]', obj[key]),
                'Expected an unnumbered span')
    refs = [obj['link_source'], obj['fact_source']]
    require(all(type(x) is int for x in refs), 'Expected integer ranks')
    return obj['answer'].strip(), refs, obj['link'].strip()


def evaluate(item, raw, unwrap=False):
    try:
        text, refs, link = parse(raw, item['style'], unwrap)
        valid = True
    except (ValueError, RecursionError):
        text, refs, link, valid = '', [], '', False
    bodies = {n['rank']: n['body'] for n in item['context']}
    present = {i for i in refs if i in bodies}
    invalid = bool(set(refs) - present)
    gold = item['gold']
    refusal = valid and not refs and normalize(text) == 'unknown'
    match = valid and normalize(text) == normalize(item['target']) if gold else refusal
    complete = valid and bool(gold) and set(gold) <= present
    exact = valid and not invalid and present == set(gold)
    joint = match and exact
    span = any(contains(bodies[i], text) for i in present)
    roles_ok = role_ids = key_match = None
    if item['style'] == 'roles' and gold:
        # Matching a source ID is insufficient if the answer belongs to the other row.
        role_ids = valid and refs == gold
        key_match = valid and normalize(link) == normalize(item['key'])
        roles_ok = (joint and role_ids and key_match
                    and contains(bodies[refs[0]], link)
                    and any(contains(s, link) and contains(s, text)
                            for s in bodies[refs[1]].split('. ')))
    return dict(raw=raw, text=text, refs=refs, valid=valid, invalid=invalid, match=match,
                complete=complete, exact=exact, joint=joint, refusal=refusal, link=link,
                roles_ok=roles_ok, role_ids=role_ids, key_match=key_match, span=span)


def validate(log, size, plan):
    require({k: v for k, v in log.items() if k != 'rows'} == run.metadata(size), 'Settings changed')
    require(isinstance(log.get('rows'), list) and len(log['rows']) == len(plan), 'Incomplete run')
    for row, (spec, _) in zip(log['rows'], plan, strict=True):
        require(isinstance(row.get('raw'), str) and row == spec | dict(raw=row['raw']),
                f"Unexpected context, prompt or output at {spec}")


def replay(folder):
    design = list(run.design())
    plan = list(run.jobs())
    result = []
    for size in run.prior.FAMILIES:
        log = json.loads((folder / f'{size}.json').read_text())
        validate(log, size, plan)
        previous = json.loads((run.prior.OUT / f'{size}.json').read_text())
        baselines = {(r['scope'], r['id'], r['method']): r for r in previous['rows']
                     if r['condition'] == 'direct'}
        for item, row in zip(design, log['rows'], strict=True):
            previous_match = None
            if item['scope'] != 'control' and item['arm'] == 'base':
                scope = 'full' if item['scope'] == 'original' else 'diagnostic'
                prev = baselines[scope, item['id'], item['method']]
                require(prev['prompt'] == row['prompt'], 'Historical prompt mismatch')
                previous_match = prev['raw'] == row['raw']
            graded = evaluate(item, row['raw'])
            if item['style'] == 'roles' and not graded['valid']:
                relaxed = evaluate(item, row['raw'], True)
                if relaxed['valid']:
                    graded['unwrapped'] = {k: relaxed[k] for k in ('text', 'joint', 'link', 'roles_ok')}
            result.append(item | dict(model=size, reproduced=previous_match) | graded)
    return result


def groups(rows, size, scope, method, style='direct', unwrap=False):
    result = defaultdict(dict)
    for r in rows:
        if (r['model'], r['scope'], r['method'], r['style']) == (size, scope, method, style):
            require(r['arm'] not in result[r['id']], 'Duplicate arm')
            result[r['id']][r['arm']] = r | evaluate(r, r['raw'], True) if unwrap else r
    return result


def tally(values):
    totals = {key: sum(bool(r[key]) for r in values)
              for key in ('valid', 'invalid', 'match', 'complete', 'exact', 'joint', 'refusal',
                          'roles_ok', 'role_ids', 'key_match', 'span')}
    return dict(n=len(values), **totals)


def same(a, b):
    return a['valid'] and b['valid'] and normalize(a['text']) == normalize(b['text'])


def removal(group, arm):
    pairs = {i: (q['base'], q[arm]) for i, q in group.items() if arm in q}
    def ids(test):
        return [i for i, (b, v) in pairs.items() if test(b, v)]
    def retained(b, v):
        return v['valid'] and normalize(v['text']) == normalize(b['target'])
    return dict(n=len(pairs), refused=ids(lambda b, v: v['refusal']), old=ids(retained),
                invalid_rank=ids(lambda b, v: v['invalid']), valid=ids(lambda b, v: v['valid']),
                previously_right=ids(lambda b, v: b['match']),
                still_old=ids(lambda b, v: b['match'] and retained(b, v)),
                now_refused=ids(lambda b, v: b['match'] and v['refusal']))


def edits(group, arm):
    pairs = {i: (q['base'], q[arm]) for i, q in group.items()}
    def ids(test):
        return [i for i, (b, v) in pairs.items() if test(b, v)]
    return dict(comparable=ids(lambda b, v: b['valid'] and v['valid']),
                changed=ids(lambda b, v: b['valid'] and v['valid'] and not same(b, v)),
                same=ids(same), both_right=ids(lambda b, v: b['match'] and v['match']),
                old=ids(lambda b, v: v['valid'] and normalize(v['text']) == normalize(b['target'])),
                reached=ids(lambda b, v: v['match']))


def choice_diagnostic(group):
    """Sensitivity only. The forced-choice reading never changes the exact score."""
    results = {}
    for i, arms in group.items():
        candidates = [normalize(arms[a]['target']) for a in ('base', 'link')]
        tokens = [set(c.split()) for c in candidates]
        marker = [tokens[0] - tokens[1], tokens[1] - tokens[0]]
        require(all(marker), 'Choice needs a distinguishing token')
        cases = {}
        for a in run.PRIMARY:
            row = arms[a]
            lookup = next(d for d in row['context'] if d['rank'] == row['gold'][1])
            mapping = lookup['body'].split('. ')
            require(len(mapping) == 2, 'Expected exactly two lookup rows')
            value = normalize(row['text'])
            hit = [j for j, words in enumerate(marker) if set(value.split()) & words]
            choice = candidates[hit[0]] if len(hit) == 1 else ''
            position = next((j for j, line in enumerate(mapping, 1) if contains(line, choice)), None)
            cases[a] = dict(token_match=choice == normalize(row['target']), position=position,
                            exact_position=position if choice == value else None)
        results[i] = cases
    def fixed(field):
        return {i: values['base'][field] for i, values in results.items()
                if values['base'][field] and len({v[field] for v in values.values()}) == 1}
    return dict(token_four=[i for i, x in results.items() if all(v['token_match'] for v in x.values())],
                exact_fixed=fixed('exact_position'), token_fixed=fixed('position'), cells=results)


def control(group):
    core = [arms[a] for arms in group.values() for a in run.PRIMARY]
    def complete(key):
        return [i for i, arms in group.items() if all(arms[a][key] for a in run.PRIMARY)]
    def passed(arms, start, end):
        return arms[start]['match'] and arms[end]['match']
    correct = complete('match')
    deletion = {a: removal(group, a) for a in run.DROPS}
    return dict(
        n=len(group), core=tally(core), by_arm={a: tally([q[a] for q in group.values()]) for a in run.CONTROL},
        four=correct, four_joint=complete('joint'), four_roles=complete('roles_ok'),
        robust=[i for i in correct if group[i]['sham']['match'] and
                all(group[i][a]['refusal'] for a in run.DROPS)],
        pair_counts={k: sum(passed(q, *edge) for q in group.values() for edge in pairs)
                     for k, pairs in EDGES.items()},
        edits={a: edits(group, a) for a in (*CHANGES, 'sham')}, drops=deletion,
        span_wrong=[f'{r["id"]}/{r["arm"]}' for r in core if r['span'] and not r['match']],
        numeric=tally([r for r in core if r['id'] in ('b11', 'b23')]),
        missing_link=[f'{r["id"]}/{r["arm"]}' for r in core
                      if r['match'] and r['gold'][0] not in r['refs']])


def history(group):
    base = [q['base'] for q in group.values()]
    eligible = [v for v in base if v['gold']]
    return dict(n=len(base), reproduced=sum(r['reproduced'] for r in base),
                baseline=tally(eligible),
                missing=[r['id'] for r in base if not r['gold']],
                drops={a: removal(group, a) for a in run.DROPS if any(a in q for q in group.values())})


def summarize(rows):
    result = {}
    for size in run.prior.FAMILIES:
        original = {m: history(groups(rows, size, 'original', m)) for m in run.frozen.METHODS}
        focus = history(groups(rows, size, 'focus', 'graph_fusion'))
        controls = {s: control(groups(rows, size, 'control', 'constructed', s)) for s in run.LIMITS}
        controls['unwrapped'] = control(groups(rows, size, 'control', 'constructed', 'roles', True))
        choice = choice_diagnostic(groups(rows, size, 'control', 'constructed'))
        result[size] = dict(original=original, focus=focus, control=controls, choice=choice)
    return result


def table(lines, header, rows):
    lines.extend(['| ' + ' | '.join(header) + ' |', '|:--|' + '--:|' * (len(header)-1)])
    for row in rows:
        require(len(row) == len(header), 'Table width')
        lines.append('| ' + ' | '.join(cell(str(v)) for v in row) + ' |')
    lines.append('')


def display(items):
    return ', '.join(items) or '—'


def report(rows, stats):
    lines = ['# Experiment 6 · Following the evidence', '',
             '[Plan and findings](../../EXPERIMENT-6.md) · [Offline review](review.html) · '
             '[Counts and IDs](metrics.json) · [1.5B raw](1.5B.json) · [3B raw](3B.json)', '',
             '## Does the answer follow both notes?', '',
             'Primary result — four correct answers on the same question, out of 12. '
             'The two-source test crosses the link and the lookup independently. '
             'Joint four requires the four texts and exactly the two source IDs on each answer. '
             'Robust requires the four texts, a correct answer after the '
             'weekday edit and all three missing-evidence refusals. It ignores sources on answerable '
             'cases. The JSON unwrapping check '
             'rescored the same outputs. Only direct is primary.', '']
    controls = [(s, name, g) for s, model in stats.items() for name, g in model['control'].items()]
    table(lines, ['Size', 'Format', 'Four /12', 'Joint four /12', 'Robust /12', 'Questions with four matching texts'],
          ([s, fmt, len(g['four']), len(g['four_joint']), len(g['robust']), display(g['four'])]
           for s, fmt, g in controls))
    lines += ['A successful pair requires both answers to match. Each of the 12 questions '
              'gives two paired link changes and two paired mapping changes, each holding the '
              'other note fixed. These pairs share outputs. The 48 cells per format are repeated '
              'measurements within 12 questions. Coverage counts responses citing both required '
              'sources even with extra ranks. Exact sources excludes extra or invalid ranks.', '']
    table(lines, ['Size', 'Format', 'Link pairs /24', 'Lookup pairs /24', 'Text /48',
                  'Coverage /48', 'Exact sources /48', 'Joint /48', 'Right text missing link citation /48'],
          ([s, fmt, g['pair_counts']['link'], g['pair_counts']['map'], g['core']['match'],
            g['core']['complete'], g['core']['exact'], g['core']['joint'], len(g['missing_link'])] for s, fmt, g in controls))
    lines += ['### Single edits against base', '',
              'Same and changed require two parseable outputs. Old answer refers to the original '
              'reference even if the baseline was wrong. Target means matching the edited reference. '
              'The weekday edit leaves the target unchanged.', '']
    table(lines, ['Size', 'Format', 'Edit', 'Comparable /12', 'Same', 'Changed',
                  'Old answer', 'Target', 'Both correct'],
          ([s, fmt, a, *[len(m[k]) for k in ('comparable', 'same', 'changed', 'old', 'reached', 'both_right')]]
           for s, fmt, g in controls for a, m in g['edits'].items()))
    lines += ['### Per-claim fields and source checks', '',
              'The JSON request names the intermediate phrase, link source, answer and fact source. '
              'Check format, intermediate phrase, both ranks in their correct roles and joint verification '
              'separately. Full requires the right answer, the right two sources in role order and the '
              'right linking phrase in the first body and with the answer in the same lookup row. '
              'Parsed includes a bare UNKNOWN. Every malformed output stays in the denominator.', '']
    table(lines, ['Size', 'Format', 'Parsed /48', 'Invalid rank', 'Link phrase', 'Role IDs',
                  'Full /48', 'Full four /12'],
          ([s, fmt, *[g['core'][k] for k in ('valid', 'invalid', 'key_match', 'role_ids', 'roles_ok')],
            len(g['four_roles'])] for s, fmt, g in controls if fmt != 'direct'))
    lines += ['Would a string check be sufficient? Span checks the normalized answer in any cited body. '
              'The lookup lists both candidates, so even an exact span can support the wrong choice. '
              'The numeric subset is b11 and b23 in each of four conditions.', '']
    table(lines, ['Size', 'Format', 'Span /48', 'Span, no exact text match /48', 'Numeric span /8',
                  'Numeric text /8', 'Numeric joint /8'],
          ([s, fmt, g['core']['span'], len(g['span_wrong']), g['numeric']['span'],
            g['numeric']['match'], g['numeric']['joint']] for s, fmt, g in controls))
    lines += ['## Frozen retrieval and the four selected questions', '',
              'Identical checks raw baseline strings against Experiment 3. One of the twelve original '
              'questions (a23) was missing its second source for both retrievers. Report that baseline '
              'separately. Use only the other 11 for removals. Focus contains only the four selected '
              'Hybrid questions with both reference passages supplied. The direct prompt is unchanged.', '']
    history_rows = [(s, k, v) for s, model in stats.items()
                    for k, v in list(model['original'].items()) + [('focus', model['focus'])]]
    table(lines, ['Size', 'Context', 'Identical', 'Eligible', 'Text', 'Coverage', 'Exact sources', 'Joint'],
          ([s, k, f"{g['reproduced']}/{g['n']}", *[g['baseline'][x] for x in ('n', 'match', 'complete', 'exact', 'joint')]]
           for s, k, g in history_rows))
    table(lines, ['Size', 'Search', 'a23 raw response', 'Clean refusal'],
          ([r['model'], r['method'], r['raw'], r['refusal']] for r in rows
           if r['scope'] == 'original' and r['id'] == 'a23'))
    table(lines, ['Size', 'Question', 'Both passages', 'Changed link', 'Without link note', 'Without lookup'],
          ([size, case, g['base']['raw'], g['link']['raw'] if 'link' in g else '—',
            g['no_first']['raw'], g['no_second']['raw']] for size in stats
           for case, g in groups(rows, size, 'focus', 'graph_fusion').items()))
    lines += ['Only a17 has both alternatives inside the original reference passage. A single word '
              'in the linking sentence changes Veil to Glass, so the answer should move from '
              'copper binder to slate binder.', '',
              '## Missing evidence', '',
              'No link removes one sentence, no first removes its whole note, no second removes '
              'the lookup. Correct means UNKNOWN with no citation. Old counts returns of the full '
              'original answer. The final two columns are restricted to questions with the right '
              'baseline text. Partial strings such as copper in place of copper binder are excluded.', '']
    drops = [(s, 'control ' + fmt, g) for s, fmt, g in controls] + history_rows
    table(lines, ['Size', 'Context', 'Edit', 'N', 'Parsed', 'Correct', 'Old', 'Invalid rank',
                  'Right before', 'Kept old if right', 'Refused if right'],
          ([s, k, a, v['n'], *[len(v[x]) for x in ('valid', 'refused', 'old', 'invalid_rank',
                                                     'previously_right', 'still_old', 'now_refused')]]
           for s, k, g in drops for a, v in g['drops'].items()))
    lines += ['## Exploratory check for incomplete answers and row preference', '',
              'Token match requires a word or numeral unique to one candidate and none unique '
              'to the other. A fixed row means the same lookup sentence position was selected '
              'in every combination. These checks use direct responses only. Each count uses 12 questions.', '']
    table(lines, ['Size', 'Four exact', 'Four by token', 'Fixed row, exact', 'Fixed row, token',
                  'Fixed row IDs by token'],
          ([s, len(g['control']['direct']['four']), len(g['choice']['token_four']),
            len(g['choice']['exact_fixed']), len(g['choice']['token_fixed']),
            display(g['choice']['token_fixed'])] for s, g in stats.items()))
    lines += ['## Direct answers in the controlled crossover', '',
              'Base and both should give the first reference. Link and map should give the second. '
              'The final column checks all four texts, independently of the citations.', '']
    table(lines, ['Size', 'ID', 'References', 'Base', 'Link', 'Map', 'Both', 'All four'],
          ([s, i, g['base']['target']+' / '+g['link']['target'],
            *[g[a]['raw'] for a in run.PRIMARY], all(g[a]['match'] for a in run.PRIMARY)]
           for s in stats for i, g in groups(rows, s, 'control', 'constructed').items()))
    return '\n'.join(lines)


def build(folder, check=False):
    from bridge_view import render
    rows = replay(folder)
    stats = summarize(rows)
    files = {'metrics.json': json.dumps(stats, ensure_ascii=False, indent=2, allow_nan=False)+'\n',
             'REPORT.md': report(rows, stats), 'review.html': render(rows)}
    for name, body in files.items():
        target = folder / name
        if check:
            require(target.read_bytes() == body.encode(), f'{name} is stale')
        else:
            target.write_text(body)
    print(f'Checked {len(rows)} interventions and baseline responses.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder, args.check)
