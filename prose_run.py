"""Experiment 9. Read unlabelled prose locally, then choose a source on a date."""
import argparse
import json
from datetime import date, timedelta
from pathlib import Path

import citation_run as prior
import dataio
import models
from report import require

OUT = dataio.ROOT / 'results' / 'prose'
DATA = {name: dataio.DATA / f'prose_{name}.json' for name in ('dev', 'test')}
NOISE = 'An archive clerk scanned this copy on August 18, 2029. '
LIMIT = 40
EXTRACT = """Find the first and last calendar days when the rule actually applies.
Ignore record creation, scanning, approval and meeting dates. A proposal alone is not a rule.
If either boundary is missing or unclear, or the plan never took effect, output UNKNOWN.
Use inclusive dates. For an explicitly excluded end date, subtract one day.
Write only two ISO dates in this format: YYYY-MM-DD to YYYY-MM-DD
Do not explain."""
DIRECT = """Which single note gives a rule that applies on the date in the question?
Require both boundaries of the rule period. Ignore document dates and unadopted plans.
If no rule applies, the dates are incomplete, or different rules both apply, return UNKNOWN.
Otherwise return just the number of the applicable note in square brackets. Do not explain."""


def read(split):
    cases = json.loads(DATA[split].read_text())
    prefix = {'dev': 'd', 'test': 'h'}[split]
    require([c['id'] for c in cases] == [f'{prefix}{n:02}' for n in range(1, 19)], 'Case IDs')
    for index, case in enumerate(cases):
        notes = case['notes']
        require(set(case) == {'id','question','notes'} and case['question'].strip(), 'Case fields')
        require(len(notes) == (2 if index < 12 else 1), 'Version count')
        for n in notes:
            require(set(n) == {'body','answer','start','end'} and n['answer'].strip() and
                    n['answer'] in n['body'] and NOISE not in n['body'], 'Missing answer')
            if len(notes) == 1:
                require(n['start'] is None and n['end'] is None, 'Expected incomplete period')
            else:
                a, b = bounds(n)
                require(a < b and b.year < 2029, 'Time window')
        if len(notes) == 2:
            a, b = bounds(notes[0])
            c, d = bounds(notes[1])
            require(a < c and b < d and notes[0]['answer'] != notes[1]['answer'], 'Distinct versions')
            gap = (c-b).days
            require((gap == 1 if index < 4 else gap > 1 if index < 8 else gap < 1), 'Boundary type')
    return cases


def bounds(note):
    return date.fromisoformat(note['start']), date.fromisoformat(note['end'])


def ranked(case):
    # Alternate the printed labels independently of chronology. Preserve them across orders.
    notes = case['notes']
    if int(case['id'][1:]) % 2 == 0:
        notes = notes[::-1]
    return dict(enumerate(notes, 1))


def messages(system, user):
    return [dict(role='system', content=system), dict(role='user', content=user)]


def extracts(split):
    for case in read(split):
        for rank, note in ranked(case).items():
            for arm, prefix in [('plain', ''), ('noise', NOISE)]:
                body = prefix + note['body']
                gold = [note['start'], note['end']] if note['start'] else None
                item = dict(id=case['id'], split=split, rank=rank, arm=arm, body=body,
                            question=case['question'], gold=gold)
                yield item, messages(EXTRACT, body)


def probes(case):
    """Choose dates using labels only to construct the test. The reader sees just the question."""
    if len(case['notes']) == 1:
        return [('unknown', date(2025, 6, 15))]
    first, second = case['notes']
    a, b = bounds(first)
    c, d = bounds(second)
    day = timedelta(days=1)
    def middle(lo, hi):
        return lo + (hi-lo)//2
    edge = c if b+day == c else middle(b+day,c-day) if b < c else middle(c,b)
    return [('early',middle(a,min(b,c-day))), ('late',middle(max(b+day,c),d)), ('edge',edge)]


def selections():
    for case in read('test'):
        docs = ranked(case)
        for probe, stamp in probes(case):
            found = [rank for rank,n in docs.items() if n['start'] and
                     bounds(n)[0] <= stamp <= bounds(n)[1]]
            gold = found[0] if len(found) == 1 else None
            for order in (('orig','reverse') if len(docs)==2 else ('orig',)):
                ranks = list(docs) if order=='orig' else list(reversed(docs))
                body = '\n\n'.join(f"[{i}] {docs[i]['body']}" for i in ranks)
                question = f"As of {stamp.isoformat()}: {case['question']}"
                item = dict(id=case['id'], probe=probe, order=order, ranks=ranks,
                            stamp=stamp.isoformat(), gold=gold)
                yield item, messages(DIRECT, body+'\n\n'+question)


def jobs(split):
    prompt_list = [msg for _,msg in extracts(split)]
    if split=='test':
        prompt_list.extend(msg for _,msg in selections())
    plan = [(prior.fingerprint(msg), msg) for msg in prompt_list]
    require(len(set(fp for fp,_ in plan)) == len(plan), 'Repeated prompt')
    return plan


def metadata(size, split):
    return prior.metadata(size) | dict(experiment=9, split=split, prose=prior.frozen.digest(DATA[split]),
                                       limits=dict(max_tokens=LIMIT))


def filename(size, split):
    return f'{size}-{split}.json'


def generate(root, size, split, out):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    plan = jobs(split)
    out.mkdir(parents=True, exist_ok=True)
    dest = out / filename(size,split)
    part = dest.with_suffix('.partial')
    if dest.exists() or part.exists():
        raise FileExistsError('Choose a fresh output directory')
    family = prior.FAMILIES[size]
    models.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tokenizer = load(str(root / family))
    sampler = make_sampler(temp=0)
    log = metadata(size, split) | dict(rows=[])
    for start in range(0, len(plan), prior.BATCH):
        batch = plan[start:start + prior.BATCH]
        tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                return_dict=False) for _, msg in batch]
        result = batch_generate(model, tokenizer, tokens, sampler=sampler, max_tokens=[LIMIT]*len(batch))
        for (fp, _), raw in zip(batch, result.texts, strict=True):
            log['rows'].append(dict(prompt=fp, raw=raw))
        dataio.dump(part, log)
        print(f"{size} {split} {len(log['rows'])}/{len(plan)}", flush=True)
    part.rename(dest)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--size', choices=prior.FAMILIES, required=True)
    parser.add_argument('--split', choices=DATA, required=True)
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'prose')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.split, args.out)
