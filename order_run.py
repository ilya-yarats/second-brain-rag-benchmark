"""Experiment 7. Cross each two-rule question with both sentence orders."""
import argparse
from pathlib import Path

import bridge_run as bridge
import citation_run as prior
import dataio
import models
from benchmark import normalize
from report import require

OUT = dataio.ROOT / 'results' / 'order'
METHODS = ('direct', 'repeat', 'filter')
ORDERS = ('orig', 'reverse')
ARMS = (*bridge.PRIMARY, *bridge.DROPS)
LIMIT = 32


def sentences(body):
    """Only complete declarative sentences from the synthetic fixture are eligible."""
    if not body.endswith('.'):
        return []
    return [s + '.' for s in body[:-1].split('. ')]


def terms(value):
    return {w for w in normalize(value).split() if len(w) >= 4 and w.isalpha()}


def select_rule(bodies, query):
    """Return a body offset and a sentence. Only visible strings enter the selector."""
    question = terms(query)
    hits = set()
    for i, body in enumerate(bodies):
        lines = sentences(body)
        if len(lines) != 2:
            continue
        a, b = map(terms, lines)
        # Parallel-looking sentences, with at least two shared content words.
        if len(a & b) < 2 or 6 * len(a & b) < len(a) + len(b):
            continue
        for j, other in enumerate(bodies):
            if j == i:
                continue
            other_words = terms(other)
            if len(question & other_words) < 2:
                continue
            for line, distinct in zip(lines, (a - b, b - a)):
                if (distinct - question) & other_words:
                    hits.add((i, line))
    return next(iter(hits)) if len(hits) == 1 else (None, '')


def reverse_rows(context, rank):
    edited = []
    for note in context:
        if note['rank'] == rank:
            lines = sentences(note['body'])
            require(len(lines) == 2 and lines[0] != lines[1], 'Need two different rows')
            note = note | dict(body=' '.join(reversed(lines)))
        edited.append(note)
    require(context != edited, 'Missing lookup')
    return edited


def prepare(context, query, method):
    require(method in METHODS, 'Unknown method')
    offset, selected = None, ''
    visible = context
    if method == 'filter':
        offset, selected = select_rule([n['body'] for n in context], query)
        if selected:
            visible = [n | dict(body=selected) if j == offset else n for j, n in enumerate(context)]
    messages = bridge.messages(visible, query, 'direct')
    if method == 'repeat':
        messages[1]['content'] = 'Question: ' + query + '\n\n' + messages[1]['content']
    return messages, selected, context[offset]['rank'] if selected else None


def design():
    base = {}
    for item in bridge.design():
        if item['scope'] != 'control' or item['style'] != 'direct' or item['arm'] not in ARMS:
            continue
        if item['arm'] == 'base':
            base[item['id']] = item['gold'][1]
        lookup_rank = base[item['id']]
        original = item['context']
        for order in ORDERS:
            if item['arm'] == 'no_second' and order == 'reverse':
                continue
            ctx = original if order == 'orig' else reverse_rows(original, lookup_rank)
            for method in METHODS:
                msg, selected, rank = prepare(ctx, item['query'], method)
                yield item | dict(method=method, order=order, context=ctx, selected=selected,
                                  selected_rank=rank, lookup_rank=lookup_rank,
                                  prompt=prior.fingerprint(msg)), msg


def jobs():
    # Deduplicate identically rendered inputs. The strict comparison still has both orders.
    unique = {}
    for row, msg in design():
        fp = row['prompt']
        require(unique.setdefault(fp, msg) == msg, 'Duplicated digest for unequal input')
    return list(unique.items())


def metadata(size):
    return prior.metadata(size) | dict(experiment=7, limits=dict(direct=LIMIT),
                                       edits=bridge.frozen.digest(bridge.EDITS))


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
    plan = jobs()
    log = metadata(size) | dict(rows=[])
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
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'order')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out)
