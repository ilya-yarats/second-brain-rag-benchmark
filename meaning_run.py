"""Experiment 12. Freeze the decision problem and vary only the language of one report."""
import argparse
import json
import re
from pathlib import Path

import citation_run as prior
import dataio
import models
import verify_run as old
from report import require

OUT = dataio.ROOT / 'results' / 'meaning'
DATA = dataio.DATA / 'meaning_test.json'
PIN = dataio.DATA / 'meaning_test.sha256'
WORDS = ('plain', 'alias', 'rewrite')
VARIANTS = ('support', 'conflict', 'agree', 'wrong', 'missing')
LIMIT = old.LIMIT
APPLIES = """Decide if a rule covers the subject in the assignment.
Read the meaning, including synonyms and paraphrases. A related but different category does not count.
Check every qualifier. The amount is hidden and irrelevant to this decision.
Output only Y if this rule applies to the assigned subject or N if it is about a different subject."""


def amount(text):
    # The fixture uses a single positive integer and a common unit in each case.
    parts = re.findall(r'[+\-−]?\d+(?:[.,]\d+)*', text)
    if len(parts) == 1 and re.fullmatch(r'[1-9][0-9]?', parts[0]):
        return int(parts[0])
    return None


def fixture():
    require(prior.frozen.digest(DATA) == PIN.read_text().strip(), 'Sealed data changed')
    cases = json.loads(DATA.read_text())
    require([c['id'] for c in cases] == [f's{i:02}' for i in range(1, 17)], 'Case IDs')
    for c in cases:
        require(set(c) == {'id', 'query', 'link', 'keys', 'aliases', 'values',
                           'first', 'second', 'rewrite'}, 'Case fields')
        for k in ('keys', 'aliases', 'values'):
            require(len(c[k]) == len(set(c[k])) == 2, 'Expected two distinct entries')
        require(len({old.normalize(x) for x in c['keys'] + c['aliases']}) == 4, 'Duplicate wording')
        numbers = [amount(x) for x in c['values']]
        units = [x.split(maxsplit=1)[1] for x in c['values']]
        require(all(numbers) and len(set(numbers)) == 2 and len(set(units)) == 1, 'Value or unit')
        for field in ('link', 'first', 'second', 'rewrite'):
            require(c[field].count('{key}') == 1 and c[field].count('{value}') == int(field != 'link'),
                    'Expected a single subject')
    return cases


def trials(case, index):
    """Use the same amounts, question and assignment for each three-way wording comparison."""
    target = index % 2
    a, b = target, 1 - target
    x, y = (case['values'][(index // 2 + j) % 2] for j in range(2))
    link = case['link'].format(key=case['keys'][a])
    for variant in VARIANTS:
        first = b if variant == 'missing' else a
        second = a if variant in ('conflict', 'agree') else b
        value = x if variant in ('agree', 'missing') else y
        proposal = y if variant == 'wrong' else x
        label = 'support' if variant == 'agree' else variant
        base = case['first'].format(key=case['keys'][first], value=x)
        for wording in WORDS:
            key = case['keys' if wording == 'plain' else 'aliases'][second]
            template = case['rewrite' if wording == 'rewrite' else 'second']
            other = template.format(key=key, value=value)
            require(base != other and amount(base) == amount(x) and amount(other) == amount(value),
                    'Reports must be distinct, each with one unambiguous quantity')
            for order in ('original', 'reverse'):
                facts = [base, other] if order == 'original' else [other, base]
                yield dict(id=case['id'], query=case['query'], text=proposal, link=link, facts=facts,
                           variant=variant, wording=wording, order=order, expected=label)


def design():
    for i, case in enumerate(fixture()):
        yield from trials(case, i)


def part_prompt(query, link, report):
    require(amount(report) is not None, 'Expected a single amount to hide')
    masked = re.sub(r'\d+', '[amount]', report)
    content = f'Question: {query}\nAssignment: {link}\nRule: {masked}\nDoes this rule apply?'
    return [dict(role='system', content=APPLIES), dict(role='user', content=content)]


def prompts(query, text, link, facts):
    return [old.prompt(query, text, link, facts), *(part_prompt(query, link, f) for f in facts)]


def combine(text, facts, parts):
    """Check the amounts only after the two independent applicability decisions."""
    labels = [p.strip() for p in parts]
    numbers = [amount(f) for f in facts]
    if (len(labels) != 2 or len(numbers) != 2 or set(labels) - {'Y', 'N'} or
            None in numbers or amount(text) is None):
        return 'invalid'
    relevant = {n for n, tag in zip(numbers, labels, strict=True) if tag == 'Y'}
    if not relevant:
        return 'missing'
    if len(relevant) > 1:
        return 'conflict'
    return 'support' if amount(text) in relevant else 'wrong'


def jobs():
    direct, parts = {}, {}
    for r in design():
        full, one, two = prompts(*old.inputs(r))
        direct[prior.fingerprint(full)] = full
        for msg in (one, two):
            parts[prior.fingerprint(msg)] = msg
    require(len(direct) == 480 and len(parts) == 128, 'Unexpected prompt reuse')
    return list(direct.items()) + list(parts.items())


def metadata(size):
    return prior.metadata(size) | dict(experiment=12, test=prior.frozen.digest(DATA),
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
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'meaning')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out)
