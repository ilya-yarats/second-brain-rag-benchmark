"""Experiment 8. Separate status labels, effective dates, edit recency and order."""
import argparse
import json
import re
from datetime import date
from pathlib import Path

import bridge_run as bridge
import citation_run as prior
import dataio
import models
import reader
from report import require

OUT = dataio.ROOT / 'results' / 'temporal'
RULES = dataio.DATA / 'temporal_rules.json'
STATUS = ('now', 'swap')
DATED = ('before', 'after', 'edited')
CORE = STATUS + DATED
NEGATIVE = ('retired', 'future', 'gap', 'overlap')
METHODS = ('direct', 'guided', 'gate')
ORDERS = ('orig', 'reverse')
LIMIT = 32
GUIDED = reader.SYSTEM.replace(
    'Prefer current rules over retired rules.',
    'Use only the rule in force for the requested time. For a current question, use the active '
    'rule and exclude retired rules. For a dated question, the requested date must be within '
    'the validity interval, including both ends. Ignore edit dates and note order. '
    'If no rule applies or conflicting rules apply, return UNKNOWN without citations.')
ISO = r'[0-9]{4}-[0-9]{2}-[0-9]{2}'


def select_visible(context, query):
    """Route a pre-grouped single policy. All records must have explicit, valid metadata."""
    if not context or len({n['title'] for n in context}) != 1:
        return []
    stamp = re.fullmatch(r'As of (' + ISO + r'): .+', query)
    if not stamp and not query.startswith('Currently: '):
        return []
    result = []
    try:
        for note in context:
            header, sep, body = note['body'].partition('\n')
            if not sep or not body.strip():
                return []
            if stamp:
                dates = re.fullmatch(r'Valid from (' + ISO + r') through (' + ISO +
                                     r')\. Edited: (' + ISO + r')\.', header)
                if not dates:
                    return []
                start, end, _ = map(date.fromisoformat, dates.groups())
                if start > end:
                    return []
                applicable = start <= date.fromisoformat(stamp[1]) <= end
            else:
                if header not in ('Status: current.', 'Status: retired.'):
                    return []
                applicable = header == 'Status: current.'
            if applicable:
                result.append(note)
    except ValueError:
        return []
    return result if len(result) == 1 else []


def controlled(rule, index, arm):
    """Compose the stimulus and an independent answer key from the experimental arm."""
    require(arm in CORE + NEGATIVE, 'Unknown arm')
    status = arm in STATUS + ('retired',)
    when = '2025-06-30' if arm == 'before' else '2025-07-01'
    query = ('Currently: ' if status else f'As of {when}: ') + rule['question']
    versions = ('earlier', 'later')
    if arm == 'retired':
        versions = ('earlier',)
    if arm == 'future':
        versions = ('later',)
        query = 'As of 2025-06-30: ' + rule['question']
    ranks = {'earlier': 1 + index % 2, 'later': 2 - index % 2}
    notes = []
    for version in versions:
        if status:
            active = (version == 'later') != (arm == 'swap')
            header = 'Status: current.' if active else 'Status: retired.'
        else:
            if version == 'earlier':
                start = '2025-01-01'
                end = '2025-07-15' if arm == 'overlap' else '2025-06-30'
                edited = '2025-09-01' if arm == 'edited' else '2024-12-15'
            else:
                start = '2025-07-02' if arm == 'gap' else '2025-07-01'
                end, edited = '2025-12-31', '2025-06-15'
            header = f'Valid from {start} through {end}. Edited: {edited}.'
        notes.append(dict(rank=ranks[version], title=rule['title'],
                          body=header + '\n' + rule['rule'].format(rule[version])))
    winner = {'now': 'later', 'swap': 'earlier', 'before': 'earlier',
              'after': 'later', 'edited': 'later'}.get(arm)
    return dict(query=query, context=sorted(notes, key=lambda n: n['rank']),
                gold=[ranks[winner]] if winner else [], target=rule[winner] if winner else 'UNKNOWN',
                other=rule['earlier' if winner == 'later' else 'later'] if winner else '',
                alternative_rank=ranks['earlier' if winner == 'later' else 'later'] if winner else None)


def original(rule, case, ids, docs):
    correct, old = case['gold'][0], rule['retired']
    require(correct in ids and old in ids and old != correct, 'Missing historical source')
    require(rule['earlier'] in docs[old]['body'] and case['answer'] == rule['later']
            and rule['later'] in docs[correct]['body'], 'Changed original values')
    return dict(query=case['query'], context=[dict(rank=j, title=docs[k]['title'], body=docs[k]['body'])
                                              for j, k in enumerate(ids, 1)],
                gold=[ids.index(correct)+1], target=case['answer'], other=rule['earlier'],
                alternative_rank=ids.index(old)+1)


def prepare(context, query, method):
    require(method in METHODS, 'Invalid method')
    visible = select_visible(context, query) if method == 'gate' else context
    if not visible:
        return [], None
    msg = bridge.messages(visible, query, 'direct')
    if method == 'guided':
        msg[0]['content'] = GUIDED
    return [n['rank'] for n in visible], msg


def design():
    docs, cases, saved = bridge.frozen.frozen()
    rules = json.loads(RULES.read_text())
    require(set(rules) == {k for k, c in cases.items() if c['kind'] == 'conflict'}, 'Expected all conflicts')
    hybrid = {r['case']: r['context'] for r in saved if r['method'] == 'graph_fusion'}
    for idx, i in enumerate(sorted(rules)):
        for arm in ('original', *CORE, *NEGATIVE):
            item = (original(rules[i], cases[i], hybrid[i], docs) if arm == 'original'
                    else controlled(rules[i], idx, arm))
            for order in ORDERS if arm in CORE else ('orig',):
                ctx = item['context'] if order == 'orig' else item['context'][::-1]
                for method in METHODS[:2] if arm == 'original' else METHODS:
                    visible, msg = prepare(ctx, item['query'], method)
                    yield item | dict(id=i, arm=arm, order=order, method=method, style='direct',
                                      context=ctx, visible=visible, blocked=msg is None,
                                      prompt=prior.fingerprint(msg) if msg else None), msg


def deletion_design():
    """Exploratory: delete exactly one source, leaving the three distractors and rank labels."""
    for base, _ in design():
        if base['arm'] != 'original':
            continue
        for arm in ('no_current', 'no_retired'):
            remove_live = arm == 'no_current'
            drop = base['gold'][0] if remove_live else base['alternative_rank']
            ctx = [n for n in base['context'] if n['rank'] != drop]
            visible, msg = prepare(ctx, base['query'], base['method'])
            yield base | dict(arm=arm, context=ctx, visible=visible, prompt=prior.fingerprint(msg),
                              gold=[] if remove_live else base['gold'],
                              target='UNKNOWN' if remove_live else base['target'],
                              alternative_rank=base['alternative_rank'] if remove_live else None), msg


INTERIOR = {'before': '2025-03-17', 'after': '2025-10-17'}


def interior_design():
    for base, _ in design():
        if base['arm'] not in INTERIOR or base['method'] != 'direct':
            continue
        stamp = INTERIOR[base['arm']]
        query = re.sub(ISO, stamp, base['query'], count=1)
        require(all(stamp not in n['body'] for n in base['context']), 'Date explicitly present')
        visible, msg = prepare(base['context'], query, 'direct')
        yield base | dict(arm='mid_'+base['arm'], query=query, visible=visible,
                          prompt=prior.fingerprint(msg)), msg


def remedy_design():
    """Run the unchanged guided and gate strategies on the same interior questions."""
    for base, _ in interior_design():
        for method in ('guided', 'gate'):
            visible, msg = prepare(base['context'], base['query'], method)
            require(msg is not None, 'Interior probe unexpectedly blocked')
            yield base | dict(method=method, visible=visible, prompt=prior.fingerprint(msg)), msg


DESIGNS = {'main': design, 'deletions': deletion_design, 'interior': interior_design,
           'remedies': remedy_design}


def jobs(probe='main'):
    unique = {}
    for item, msg in DESIGNS[probe]():
        if msg is not None:
            require(unique.setdefault(item['prompt'], msg) == msg, 'Fingerprint collision')
    return list(unique.items())


def metadata(size, probe='main'):
    base = prior.metadata(size) | dict(experiment=8, limits=dict(direct=LIMIT),
                                       policies=bridge.frozen.digest(RULES))
    return base | dict(probe=probe) if probe != 'main' else base


def log_path(folder, size, probe='main'):
    require(probe in DESIGNS, 'Unknown probe')
    return folder / (f'{size}.json' if probe == 'main' else f'{size}-{probe}.json')


def generate(root, size, out, probe='main'):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    out.mkdir(parents=True, exist_ok=True)
    dest = log_path(out, size, probe)
    part = dest.with_suffix('.partial')
    if dest.exists() or part.exists():
        raise FileExistsError('Choose a fresh output directory')
    family = prior.FAMILIES[size]
    models.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tokenizer = load(str(root / family))
    sampler = make_sampler(temp=0)
    plan = jobs(probe)
    log = metadata(size, probe) | dict(rows=[])
    for start in range(0, len(plan), prior.BATCH):
        batch = plan[start:start + prior.BATCH]
        tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                return_dict=False) for _, msg in batch]
        result = batch_generate(model, tokenizer, tokens, sampler=sampler, max_tokens=[LIMIT] * len(batch))
        for (fp, _), raw in zip(batch, result.texts, strict=True):
            log['rows'].append(dict(prompt=fp, raw=raw))
        dataio.dump(part, log)
        print(f"{size} {len(log['rows'])}/{len(plan)}", flush=True)
    part.rename(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--size', choices=prior.FAMILIES, required=True)
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'temporal')
    probes = parser.add_mutually_exclusive_group()
    for name in ('deletions', 'interior', 'remedies'):
        probes.add_argument('--'+name, dest='probe', action='store_const', const=name, default='main')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out, args.probe)
