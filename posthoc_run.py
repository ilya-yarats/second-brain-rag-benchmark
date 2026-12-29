"""Experiment 10. Select evidence for a frozen answer within its original context."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import citation_run as prior
import dataio
import models
import pointer_run
import pointer_score
from benchmark import normalize
from report import require

OUT = dataio.ROOT / 'results' / 'posthoc'
INPUTS = {
    '1.5B': '5df61642071b049de67cc75c86949a0a7e9728ba4ce6dedfc5bca5025009335f',
    '3B': '8297fed39b181e365c5ddc9eb4d2da28a816340ad24f7c51518bdcd738bda87b',
}
LIMIT = 24
SYSTEM = """Check whether the numbered sentences support the proposed answer to the question.
Treat the proposed answer as unverified. Prefer current rules over retired ones.
Select the smallest complete set of supporting sentences. When a link is needed,
include both the sentence establishing the link and the sentence giving the final fact.
If any required evidence is missing or the answer is wrong, output UNKNOWN.
Otherwise output only the selected sentence numbers in square brackets, separated by spaces.
Do not repeat or change the answer. Do not explain."""
STOP = set("""a an the and for of in at from on to during with without by over under into as
is are be was were been has have had do does did can would should could may must will
it its their they we our this that those these which who where when how what why if
then than or not also many much long after before while each any all both""".split())


def eligible(text):
    return normalize(text) not in ('', 'unknown')


def terms(text):
    return set(normalize(text).split()) - STOP


def visible(notes, context):
    """Only printed titles and body sentences. IDs carry no features."""
    return ({note: notes[note]['title'] for note in context},
            {sid: body for sid, (_, body) in pointer_run.sentences(notes, context).items()})


def select(query, text, titles, sentences):
    """Return first span and best linked set. Stable ties favor fewer notes then print order."""
    if not eligible(text):
        return [], []
    span = ' ' + normalize(text) + ' '
    anchors = [s for s, body in sentences.items() if span in ' ' + normalize(body) + ' ']
    if not anchors:
        return [], []
    q = terms(query)
    ignore = q | terms(text)
    parents = {s: s.split('.')[0] for s in sentences}
    words = {s: terms(body) for s, body in sentences.items()}
    features = {s: words[s] | terms(titles[parents[s]]) for s in words}
    docs = {note: set() for note in titles}
    for s, tokens in features.items():
        docs[parents[s]].update(tokens)
    df = Counter(t for tokens in docs.values() for t in tokens)

    def score(tokens):
        return sum(6 - df[t] for t in tokens & q)

    candidates = []
    for a in anchors:
        candidates.append((score(features[a]), [a]))
        for b in sentences:
            if parents[b] == parents[a]:
                continue
            if len((features[b] - features[a]) & q) < 2:
                continue
            if not ((words[b] & features[a]) - ignore):
                continue
            candidates.append((score(features[a] | features[b]) - 5, [a, b]))
    best = max(candidates, key=lambda c: (c[0], -len(c[1])))[1]
    return anchors[:1], best


def prompt(notes, context, query, text):
    """Reuse the exact sentence display, without the original answer prompt or references."""
    messages, _ = pointer_run.prompt(notes, context, query, 'sentences')
    return [dict(role='system', content=SYSTEM),
            dict(role='user', content=messages[1]['content'] + '\nProposed answer: ' + text)]


def decode(raw, lookup):
    if raw is None:
        return [], 'skipped'
    value = raw.strip()
    if value == 'UNKNOWN':
        return [], 'unknown'
    if not re.fullmatch(r'(?:\[[1-9][0-9]*\]\s*)+', value):
        return [], 'malformed'
    numbers = set(map(int, re.findall(r'[0-9]+', value)))
    if max(numbers) > len(lookup):
        return [], 'invalid_id'
    return [lookup[n-1] for n in sorted(numbers)], 'ok'


def frozen():
    for size, pin in INPUTS.items():
        require(prior.frozen.digest(pointer_run.OUT / pointer_run.filename(size)) == pin,
                'Experiment 4 input changed')
    return pointer_score.replay(pointer_run.OUT)


def proposals(source, size):
    """All original rows first. Labels define separate deletion tests only."""
    rows = [r for r in source['rows'] if r['model'] == size]
    for r in rows:
        yield r, r['context'], None
    for r in rows:
        if len(r['gold']) == 2 and set(r['gold']) <= set(r['context']):
            for dropped in r['gold']:
                yield r, [n for n in r['context'] if n != dropped], dropped


def jobs(source, size):
    plan = {}
    for r, ctx, _ in proposals(source, size):
        text = r['arms']['sentences']['text']
        if eligible(text):
            msg = prompt(source['notes'], ctx, r['query'], text)
            plan[prior.fingerprint(msg)] = msg
    return list(plan.items())


def metadata(size):
    return prior.metadata(size) | dict(experiment=10, input_sha256=INPUTS[size],
                                       limits=dict(max_tokens=LIMIT))


def generate(root, size, out):
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    plan = jobs(frozen(), size)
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
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'posthoc')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.size, args.out)
