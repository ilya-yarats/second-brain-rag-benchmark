"""Experiment 6. Fixed retrieval, surgical deletions and crossed evidence edits."""
import argparse
import json
from pathlib import Path

import citation_run as prior
import dataio
import models
import passage_run as frozen
import reader
from citation_score import ROLES
from report import require

OUT = dataio.ROOT / 'results' / 'bridge'
EDITS = dataio.DATA / 'bridge_edits.json'
FOCUS = ('a05', 'a17', 'c05', 'c11')
PRIMARY = ('base', 'link', 'map', 'both')
DROPS = ('no_link', 'no_first', 'no_second')
CONTROL = (*PRIMARY, 'sham', *DROPS)
LIMITS = {'direct': 32, 'roles': 96}
# (link, lookup) ranks for the constructed set. Vary both ranks and their relative order.
POSITIONS = ((1, 4), (5, 3), (2, 1), (3, 5), (4, 2), (3, 1),
             (1, 5), (2, 4), (4, 3), (5, 2), (3, 2), (1, 4))
SYSTEM = """Answer from the supplied notes only. These questions require two linked facts.
If either fact is missing, return just UNKNOWN without any citation.
Otherwise return one JSON object with exactly these four fields, without Markdown.
"link" is the shortest exact phrase connecting the two notes.
"link_source" is the integer rank of the note identifying the link for this question.
"answer" is the shortest exact answer span, including units if applicable.
"fact_source" is the integer rank of the note giving the answer for that link.
Use the printed ranks in square brackets. Do not include brackets inside the JSON."""


def notes(docs, ids):
    return {k: dict(rank=n, id=k, title=docs[k]['title'], body=docs[k]['body'])
            for n, k in enumerate(ids, 1)}


def messages(context, query, style):
    snippets = [f"[{n['rank']}] {n['title']}\n{n['body']}" for n in context]
    return [dict(role='system', content=reader.SYSTEM if style == 'direct' else SYSTEM),
            dict(role='user', content='\n\n'.join(snippets + ['Question: ' + query]))]


def entry(case, docs, scope, method, arm, style='direct', key='', target=None):
    left, right = ROLES[case['id']]
    visible = {k: n for k, n in docs.items() if not (
        (arm == 'no_first' and k == left) or (arm == 'no_second' and k == right))}
    context = sorted(visible.values(), key=lambda note: note['rank'])
    supported = arm not in DROPS and left in visible and right in visible
    gold = [visible[k]['rank'] for k in (left, right)] if supported else []
    return dict(id=case['id'], scope=scope, method=method, arm=arm, style=style,
                query=case['query'], context=context, gold=gold, key=key if supported else '',
                target=(target or case['answer']) if supported else 'UNKNOWN')


def original(docs, case, saved, passages):
    i = case['id']
    left, right = ROLES[i]
    ctx, method = saved['context'], saved['method']
    base = notes(docs, ctx)
    yield entry(case, base, 'original', method, 'base')
    if right not in base:
        require(i == 'a23', 'Unexpected missing source')
        return
    require(left in base, 'Missing linking note')
    for arm in DROPS:
        view = base.copy()
        if arm == 'no_link':
            body = base[left]['body']
            require(body.count(passages[0]) == 1, 'Ambiguous removal')
            view[left] = base[left] | dict(body=' '.join(body.replace(passages[0], '').split()))
        yield entry(case, view, 'original', method, arm)
    if i not in FOCUS or method != 'graph_fusion':
        return
    # Reuse only the two previously supplied passages, including original titles and ranks.
    focus = {k: base[k] | dict(body=s) for k, s in zip((left, right), passages, strict=True)}
    for arm in ('base', 'no_first', 'no_second'):
        yield entry(case, focus, 'focus', method, arm)
    if i == 'a17':
        require(passages[0].count('Veil') == 1 and 'Glass' in passages[1], 'a17 changed')
        other = focus | {left: focus[left] | dict(body=passages[0].replace('Veil', 'Glass'))}
        yield entry(case, other, 'focus', method, 'link', target='slate binder')


def controlled(docs, case, hybrid, passage, edit, index):
    left, right = ROLES[case['id']]
    keys = edit['keys']
    answers = [case['answer'], edit['alternate']]
    require(len(set(keys)) == len(set(answers)) == 2, 'Identical alternatives')
    require(passage.count(keys[0]) == 1 and keys[1] not in passage, 'Link must be replaceable')
    order = POSITIONS[index]
    others = iter([k for k in hybrid if k not in (left, right)][:3])
    ids = [left if n == order[0] else right if n == order[1] else next(others) for n in range(1, 6)]
    base = notes(docs, ids)
    for style in LIMITS:
        for arm in CONTROL:
            pick, swap = int(arm in ('link', 'both')), int(arm in ('map', 'both'))
            day = 'Wednesday' if arm == 'sham' else 'Tuesday'
            link = passage.replace(keys[0], keys[pick]) + ' ' if arm != 'no_link' else ''
            link += f'The entry was filed on {day}.'
            order_in_note = (0, 1) if index % 2 == 0 else (1, 0)
            mapping = ' '.join(edit['row'].format(key=keys[j], answer=answers[j ^ swap])
                               for j in order_in_note)
            view = base | {left: base[left] | dict(body=link),
                           right: base[right] | dict(title=edit['title'], body=mapping)}
            yield entry(case, view, 'control', 'constructed', arm, style, keys[pick], answers[pick ^ swap])


def design():
    docs, cases, saved = frozen.frozen()
    key = json.loads((frozen.FOLDER / 'sentences.json').read_text())
    edits = json.loads(EDITS.read_text())
    require(set(edits) == set(ROLES) == {i for i, c in cases.items() if c['kind'] == 'bridge'},
            'Missing bridge case')
    cases_in_order = sorted(edits)
    passages = {}
    hybrid = {}
    for i in cases_in_order:
        refs = key[i]
        require([s.split('.')[0] for s in refs] == list(ROLES[i]), 'Unexpected passage roles')
        passages[i] = [frozen.sentences(docs[k])[int(s.split('.')[1])-1]
                       for k, s in zip(ROLES[i], refs, strict=True)]
    direct = []
    for row in saved:
        i = row['case']
        if i in edits:
            if row['method'] == 'graph_fusion':
                hybrid[i] = row['context']
            direct.extend(original(docs, cases[i], row, passages[i]))
    yield from direct
    for index, i in enumerate(cases_in_order):
        yield from controlled(docs, cases[i], hybrid[i], passages[i][0], edits[i], index)


def jobs():
    for item in design():
        msg = messages(item['context'], item['query'], item['style'])
        spec = {k: item[k] for k in ('id', 'scope', 'method', 'style', 'arm')}
        yield spec | dict(prompt=prior.fingerprint(msg)), msg


def metadata(size):
    return prior.metadata(size) | dict(experiment=6, limits=LIMITS, edits=frozen.digest(EDITS))


def generate(root, size, out):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    out.mkdir(parents=True, exist_ok=True)
    dest = out / f'{size}.json'
    part = dest.with_suffix('.partial')
    if dest.exists() or part.exists():
        raise FileExistsError('Choose a fresh output directory')
    family = prior.FAMILIES[size]
    models.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tokenizer = load(str(root / family))
    sampler = make_sampler(temp=0)
    plan = list(jobs())
    log = metadata(size) | dict(rows=[])
    # Finish all 103 historical/diagnostic prompts first. All 16 variants of each
    # constructed question then fit in one batch, with the same budget within each style.
    blocks = [[pair for pair in plan if (pair[0]['scope'] == 'control') == c] for c in (False, True)]
    for block in blocks:
        for start in range(0, len(block), prior.BATCH):
            batch = block[start:start + prior.BATCH]
            tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                    return_dict=False) for _, msg in batch]
            limits = [LIMITS[row['style']] for row, _ in batch]
            result = batch_generate(model, tokenizer, tokens, sampler=sampler, max_tokens=limits)
            for (spec, _), raw in zip(batch, result.texts, strict=True):
                log['rows'].append(spec | dict(raw=raw))
            dataio.dump(part, log)
            print(f"{size} {len(log['rows'])}/{len(plan)}", flush=True)
    part.rename(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--size', choices=prior.FAMILIES, required=True)
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'bridge')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out)
