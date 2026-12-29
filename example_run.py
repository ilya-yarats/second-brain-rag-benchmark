"""Run the new, fixed-context example study with verified local readers only."""
import argparse
import json
from pathlib import Path

import dataio
import models
import reader
from benchmark import normalize
from citation_run import BATCH, FAMILIES, fingerprint
from pointer_run import EXAMPLES
from report import require

FIXTURE = dataio.DATA / 'example_holdout.json'
OUT = dataio.ROOT / 'results' / 'examples'
TYPES = ('measurement', 'quantity', 'attribute', 'item')
SLOTS = {'A': (0, 0), 'B': (1, 1), 'AB': (0, 1), 'BA': (1, 0),
         'warn_A': (0, 0), 'warn_B': (1, 1)}
ARMS = (*SLOTS, 'unknown_only', 'none')
BUDGET = 32
WARNING = ('Examples show formatting only. Never use them as evidence. '
           'Check that the answer appears verbatim in a supplied note. Otherwise output UNKNOWN.')
MARKERS = {'cobalt', 'blue', '12', 'ivory', 'prism', '47'}


def contains(text, phrase):
    """A contiguous normalized span, respecting token boundaries."""
    return bool(normalize(phrase)) and f' {normalize(phrase)} ' in f' {normalize(text)} '


def fixture():
    projects = json.loads(FIXTURE.read_text())
    old_docs, old_queries = dataio.load()
    seen = {normalize(c['query']) for c in old_queries}
    bodies = {normalize(d['body']) for d in old_docs.values()}
    docs, cases = {}, []
    require(len(projects) == len({p['name'] for p in projects}) == 24, 'Project count or names')
    for number, p in enumerate(projects, 1):
        project = f'P{number:02d}'
        require(set(p) == {'name', 'notes', 'known', 'missing'} and len(p['notes']) == 5, project)
        require(len(p['known']) == len(p['missing']) == len(TYPES), project)
        ids = []
        for n, (title, body) in enumerate(p['notes'], 1):
            require(title.strip() and body.strip() and normalize(body) not in bodies, project)
            bodies.add(normalize(body))
            key = f'{project}.{n}'
            docs[key] = dict(title=title, body=body)
            ids.append(key)
        # The order uses the project and note IDs only. Every note is always supplied.
        context = sorted(ids, key=lambda k: fingerprint(['experiment5', k]))
        require(len({rank for _, _, rank in p['known']}) == 4, project)
        for j, item in enumerate(p['known'] + p['missing']):
            if j < len(TYPES):
                query, answer, rank = item
                require(type(rank) is int and 1 <= rank <= 5, project)
                gold = [ids[rank-1]]
                require(answer in docs[gold[0]]['body'] and normalize(answer) != 'unknown', query)
                require([k for k in ids if contains(docs[k]['body'], answer)] == gold, query)
                require(not contains(query, answer), query)
            else:
                query, answer, gold = item, 'UNKNOWN', []
            require(isinstance(query, str) and query.endswith('?') and normalize(query) not in seen, project)
            seen.add(normalize(query))
            cases.append(dict(id=f'{project}q{j+1}', project=project, name=p['name'],
                              kind=TYPES[j % len(TYPES)], query=query, answer=answer,
                              gold=gold, context=context))
    visible = [v for d in docs.values() for v in d.values()] + [q['query'] for q in cases]
    for text in visible:
        require(not set(normalize(text).split()) & (MARKERS | {'unknown'}), text)
    return docs, cases


def examples(arm):
    if arm in ('unknown_only', 'none'):
        return ()
    return tuple(slot[i] for slot, i in zip(EXAMPLES, SLOTS[arm], strict=True))


def system(arm):
    base, block = reader.SYSTEM.split('\nExample formats:\n')
    if arm == 'none':
        return base
    if arm == 'unknown_only':
        return base + '\nExample formats:\nUNKNOWN'
    if arm.startswith('warn_'):
        base += '\n' + WARNING
    for slot, phrase in zip(EXAMPLES, examples(arm), strict=True):
        block = block.replace(slot[0], phrase)
    return base + '\nExample formats:\n' + block


def jobs(docs, cases):
    for case in cases:
        user = reader.prompt(docs, case['context'], case['query'])[1]
        for arm in ARMS:
            messages = [dict(role='system', content=system(arm)), user]
            row = dict(id=case['id'], condition=arm, context=case['context'],
                       prompt=fingerprint(messages))
            yield row, messages


def metadata(size):
    family = FAMILIES[size]
    assets = {k: v for k, v in models.FILES.items() if k.startswith(family + '/')}
    return dict(experiment=5, dataset=fingerprint(json.loads(FIXTURE.read_text())), size=size,
                model=list(models.REVISIONS[family]), assets=fingerprint(assets), arms=list(ARMS),
                max_tokens=BUDGET, temperature=0, seed=0, batch=BATCH)


def generate(root, size, out):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    out.mkdir(parents=True, exist_ok=True)
    target = out / f'{size}.json'
    partial = target.with_suffix('.partial')
    if target.exists() or partial.exists():
        raise FileExistsError('Choose a fresh output folder')
    family = FAMILIES[size]
    models.prepare(root, (family,), True)
    plan = list(jobs(*fixture()))
    require(BATCH % len(ARMS) == 0, 'Split paired variants')
    mx.random.seed(0)
    model, tokenizer = load(str(root / family))
    sampler = make_sampler(temp=0)
    log = metadata(size) | dict(rows=[])
    for start in range(0, len(plan), BATCH):
        batch = plan[start:start+BATCH]
        tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                return_dict=False) for _, msg in batch]
        for j in range(0, len(tokens), len(ARMS)):
            for group in (tokens[j:j+4], tokens[j+4:j+6]):
                require(len({len(t) for t in group}) == 1, 'Example substitution changed token count')
        result = batch_generate(model, tokenizer, tokens, sampler=sampler, max_tokens=BUDGET)
        for (row, _), raw in zip(batch, result.texts, strict=True):
            log['rows'].append(row | dict(raw=raw))
        dataio.dump(partial, log)
        print(f"{size} {len(log['rows'])}/{len(plan)}", flush=True)
    partial.rename(target)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--models', type=Path, required=True)
    cli.add_argument('--size', choices=FAMILIES, required=True)
    cli.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'examples')
    args = cli.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out)
