"""Generate four paired citation prompts from the original saved top fives, locally."""
import argparse
from itertools import product
from pathlib import Path

import citation_run as prior
import dataio
import models
import passage_run as frozen
import reader

OUT = dataio.ROOT / 'results' / 'pointers'
ARMS = ('direct', 'sentences', 'relabel', 'swap')
POINTERS = ('sentences', 'relabel')
EXAMPLES = (('cobalt blue', 'ivory prism'), ('12 metres', '47 litres'))
BUDGET = 32
SENTENCE_SYSTEM = reader.SYSTEM.replace(
    'Cite the number of the supporting note in square brackets. Cite both numbers if a link\n'
    'between two notes is needed.',
    'Cite the number of each supporting sentence in square brackets. If a link between two notes '
    'is needed, cite both the linking sentence and the sentence with the final fact.')


def sentences(docs, context):
    return {sid: (rank, body) for _, rank, sid, body in frozen.candidates(docs, context)}


def labels(context, count, relabel):
    """Assign a single deterministic cycle so every displayed number changes."""
    result = list(range(1, count + 1))
    if relabel:
        cycle = sorted(result, key=lambda i: prior.fingerprint([context, i]))
        for i, j in zip(cycle, cycle[1:] + cycle[:1]):
            result[i-1] = j
    return result


def prompt(docs, context, query, arm):
    if arm in ('direct', 'swap'):
        messages = reader.prompt(docs, context, query)
        if arm == 'swap':
            for old, new in EXAMPLES:
                messages[0]['content'] = messages[0]['content'].replace(old, new)
        return messages, []
    if arm not in POINTERS:
        raise ValueError(arm)
    choices = sentences(docs, context)
    numbers = labels(context, len(choices), arm == 'relabel')
    lookup = [None] * len(choices)
    groups = [[docs[note]['title']] for note in context]
    for num, (sid, (rank, body)) in zip(numbers, choices.items(), strict=True):
        groups[rank-1].append(f'[{num}] {body}')
        lookup[num-1] = sid
    text = '\n\n'.join(['\n'.join(lines) for lines in groups] + ['Question: ' + query])
    return [dict(role='system', content=SENTENCE_SYSTEM), dict(role='user', content=text)], lookup


def jobs():
    docs, questions, saved = frozen.frozen()
    for item in saved:
        i, ctx = item['case'], item['context']
        for arm in ARMS:
            messages, lookup = prompt(docs, ctx, questions[i]['query'], arm)
            row = dict(id=i, method=item['method'], context=ctx, condition=arm,
                       lookup=lookup, prompt=prior.fingerprint(messages))
            yield row, messages


def probe_jobs():
    """Exploratory c24 factorial, then a separate abstention-only control."""
    docs, questions, saved = frozen.frozen()
    for item in saved:
        if item['case'] != 'c24':
            continue
        ctx = item['context']
        for first, number, unit in product(EXAMPLES[0], ('12', '47'), ('metres', 'litres')):
            second = f'{number} {unit}'
            messages = reader.prompt(docs, ctx, questions['c24']['query'])
            messages[0]['content'] = reader.SYSTEM.replace('cobalt blue', first).replace('12 metres', second)
            yield dict(id='c24', method=item['method'], context=ctx, condition='factorial',
                       first=first, second=second, prompt=prior.fingerprint(messages)), messages
    for item in saved:
        i, ctx = item['case'], item['context']
        if questions[i]['kind'] != 'unanswerable':
            continue
        messages = reader.prompt(docs, ctx, questions[i]['query'])
        messages[0]['content'] = reader.SYSTEM.split('\nExample formats:')[0]
        yield dict(id=i, method=item['method'], context=ctx, condition='no_examples',
                   prompt=prior.fingerprint(messages)), messages


def metadata(size, probe=False):
    arms = ('factorial', 'no_examples') if probe else ARMS
    return prior.metadata(size) | dict(limits={a: BUDGET for a in arms}, experiment=4)


def filename(size, probe=False):
    return size + ('-probe.json' if probe else '.json')


def generate(root, size, out, probe=False):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    out.mkdir(parents=True, exist_ok=True)
    dest = out / filename(size, probe)
    part = dest.with_suffix('.partial')
    if dest.exists() or part.exists():
        raise FileExistsError('Choose a fresh output directory')
    family = prior.FAMILIES[size]
    models.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tokenizer = load(str(root / family))
    sampler = make_sampler(temp=0)
    plan = list(probe_jobs() if probe else jobs())
    log = metadata(size, probe) | dict(rows=[])
    for start in range(0, len(plan), prior.BATCH):
        batch = plan[start:start + prior.BATCH]
        tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                return_dict=False) for _, msg in batch]
        if probe and start == 0:
            if any(len({len(t) for t in tokens[n:n+8]}) != 1 for n in (0, 8)):
                raise ValueError('Factorial examples changed prompt length')
        if not probe and any(len(tokens[i]) != len(tokens[i+3]) for i in range(0, len(batch), 4)):
            raise ValueError('Swapped examples changed prompt length')
        result = batch_generate(model, tokenizer, tokens, sampler=sampler, max_tokens=BUDGET)
        for (spec, _), raw in zip(batch, result.texts, strict=True):
            log['rows'].append(spec | dict(raw=raw))
        dataio.dump(part, log)
        print(f"{size} {len(log['rows'])}/{len(plan)}", flush=True)
    part.rename(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--size', choices=prior.FAMILIES, required=True)
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'pointers')
    parser.add_argument('--probe', action='store_true', help='Only the extra example and refusal controls')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out, args.probe)
