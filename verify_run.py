"""Experiment 11. Verify fixed proposals against two competing reports, offline."""
import argparse
import json
from pathlib import Path

import bridge_run
import citation_run as prior
import dataio
import models
import posthoc_run
from benchmark import normalize
from example_run import contains
from report import require

OUT = dataio.ROOT / 'results' / 'verify'
DATA = dataio.DATA / 'verify_test.json'
SEALED = '0b28e1e6199e477ff970ba366c06b2d33c5da865338d707043beb16a2f503b4d'
SAVED = 'd00c44874ac8570d4c6a1fd287013611a2041f98f39f59077896a71427209ae3'
LIMIT = 5
CODES = {'S': 'support', 'W': 'wrong', 'C': 'conflict', 'M': 'missing'}
VARIANTS = ('support', 'wrong', 'conflict', 'missing', 'agree')
SYSTEM = """Check a proposed answer. The assignment identifies the exact subject or condition.
The two reports have equal authority. The question has only one possible value for each subject.
Compare the full subject in the assignment with each report. Ignore reports about other subjects.
Choose one label:
S if the applicable reports support the answer and agree.
W if the applicable reports agree on a different answer.
C if the applicable reports contradict each other for the same subject.
M if neither report covers the required subject.
Output exactly one letter: S, W, C or M. Do not explain."""


def decide(query, text, link, facts):
    """A word-overlap filter for a single-valued relation. No labels or annotated keys."""
    hits = [contains(f, text) for f in facts]
    span = 'support' if any(hits) else 'missing'
    terms = posthoc_run.terms
    cues = terms(link) - terms(query) - terms(text)
    overlap = [cues & terms(f) for f in facts]
    scores = [len(s) for s in overlap]
    verdict = 'missing'
    if max(scores):
        if scores[0] != scores[1]:
            verdict = 'support' if hits[scores.index(max(scores))] else 'wrong'
        elif overlap[0] == overlap[1]:
            # A shared category alone (e.g. "enclave") is weak evidence of identity.
            common = overlap[0]
            if len(common) >= 2 or any(c.isdigit() for w in common for c in w):
                verdict = 'conflict' if hits[0] != hits[1] else 'support' if hits[0] else 'wrong'
    return dict(span=span, lexical=verdict), [sorted(group) for group in overlap]


def prompt(query, text, link, facts):
    body = (f'Question: {query}\nProposed answer: {text}\nAssignment: {link}\n'
            f'Report 1: {facts[0]}\nReport 2: {facts[1]}')
    return [dict(role='system', content=SYSTEM), dict(role='user', content=body)]


def decode(raw):
    return CODES.get(raw.strip(), 'invalid')


def replay():
    """Retrieve only the two selected documents. Preserve the lookup's printed order."""
    path = posthoc_run.OUT / 'alternatives.json'
    require(prior.frozen.digest(path) == SAVED, 'Experiment 10 selections changed')
    archive = {(r['id'], r['arm']): r for r in bridge_run.design()
               if r['scope'] == 'control' and r['style'] == 'direct'}
    for old in json.loads(path.read_text()):
        if len(old['selected']) != 2:
            continue
        source = archive[old['id'], old['variant']]
        docs = {doc['id']: doc for doc in source['context']}
        anchor, other = old['selected']
        sentences = posthoc_run.visible(docs, list(docs))[1]
        require([sentences[anchor], sentences[other]] == old['quotes'], 'Changed quotation')
        facts = prior.frozen.sentences(docs[anchor.split('.')[0]])
        require(len(facts) == 2 and anchor.split('.')[0] != other.split('.')[0], 'Expected two notes')
        yield dict(scope='replay', id=old['id'], variant=old['variant'], order='original',
                   query=source['query'], text=old['text'], link=sentences[other], facts=facts,
                   expected='support' if old['correct'] else 'wrong')


def fixture():
    require(prior.frozen.digest(DATA) == SEALED, 'Sealed test data changed')
    cases = json.loads(DATA.read_text())
    require([c['id'] for c in cases] == [f'h{i:02}' for i in range(1, 21)], 'Case IDs')
    for c in cases:
        require(set(c) == {'id', 'query', 'link', 'first', 'second', 'keys', 'values'}, 'Case fields')
        for field, n in [('keys', 3), ('values', 2)]:
            require(len(c[field]) == len(set(map(normalize, c[field]))) == n, 'Duplicate entries')
            require(all(normalize(x) and not contains(c['query'], x) for x in c[field]), 'Question leak')
        for field in ('link', 'first', 'second'):
            require(c[field].count('{key}') == 1 and c[field].count('{value}') == int(field != 'link'),
                    'Expected one subject per statement')
    return cases


def trials(case, index):
    """Rotate keys and values, counterbalance which sentence template carries the match."""
    a, b, c = (case['keys'][(index+j) % 3] for j in range(3))
    x, y = (case['values'][(index+j) % 2] for j in range(2))
    candidate = x if index % 4 in (0, 3) else y
    for variant in VARIANTS:
        subject = c if variant == 'missing' else a
        other = a if variant in ('conflict', 'agree') else b
        value = x if variant == 'agree' else y
        text = candidate if variant in ('missing', 'conflict') else y if variant == 'wrong' else x
        pairs = [(a, x), (other, value)]
        if (index//2) % 2:
            pairs.reverse()
        facts = [case[field].format(key=k, value=v)
                 for field, (k, v) in zip(('first', 'second'), pairs, strict=True)]
        require(any(contains(f, text) for f in facts), 'Missing proposal')
        for order in ('original', 'reverse'):
            yield dict(scope='test', id=case['id'], variant=variant, order=order,
                       query=case['query'], text=text, link=case['link'].format(key=subject),
                       facts=facts if order == 'original' else facts[::-1],
                       expected='support' if variant == 'agree' else variant)


def design():
    yield from replay()
    for index, case in enumerate(fixture()):
        yield from trials(case, index)


def inputs(row):
    return row['query'], row['text'], row['link'], row['facts']


def jobs():
    plan = {}
    for row in design():
        msg = prompt(*inputs(row))
        plan[prior.fingerprint(msg)] = msg
    return list(plan.items())


def metadata(size):
    return prior.metadata(size) | dict(experiment=11, test=SEALED, selections=SAVED,
                                       limits=dict(max_tokens=LIMIT))


def generate(root, size, out):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    plan = jobs()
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
    log = metadata(size) | dict(rows=[])
    for start in range(0, len(plan), prior.BATCH):
        batch = plan[start:start + prior.BATCH]
        tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                return_dict=False) for _, msg in batch]
        result = batch_generate(model, tokenizer, tokens, sampler=sampler, max_tokens=[LIMIT]*len(batch))
        for (fp, _), raw in zip(batch, result.texts, strict=True):
            log['rows'].append(dict(prompt=fp, raw=raw))
        dataio.dump(part, log)
        print(f"{size} {len(log['rows'])}/{len(plan)}", flush=True)
    part.rename(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--size', choices=prior.FAMILIES, required=True)
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'verify')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out)
