"""Local generation for the paired citation experiment. No network or label-based retries."""
import argparse
import hashlib
import json
from pathlib import Path

import dataio
import models
import passage_run as frozen
import reader

OUT = dataio.ROOT / 'results' / 'citations'
FAMILIES = {'1.5B': 'reader', '3B': 'reader3'}
LIMITS = {'direct': 32, 'json_set': 160, 'json_steps': 160}
ORDER_LIMITS = {'ordered': 32}
BATCH = 16
ORDERED_SYSTEM = reader.SYSTEM.replace(
    'Cite both numbers if a link\nbetween two notes is needed.',
    'If a link between two notes is needed, first cite the note identifying the link '
    'and then cite the note giving the final fact.')
INSTRUCTION = """Answer from the numbered notes only. Prefer current rules over retired ones.
Copy the shortest exact answer span, including units if applicable. Do not explain.
Include every note needed to support the answer and no unrelated notes. For a link
between notes, include both the evidence identifying the link and the final fact.
Use the integer printed in brackets before each note as its source ID.
Return exactly one JSON object, without markdown or surrounding prose.
"""
SCHEMA = {
    'json_set': """Use two fields: "answer" (string) and "sources" (array of integer source IDs).
List the source IDs for all supporting evidence.
If evidence is insufficient return {"answer":"UNKNOWN","sources":[]}.""",
    'json_steps': """Use two fields: "answer" (string) and "steps" (array of objects).
For each supporting fact, include a separate object with "claim" (a short, verbatim
quote from the note body) and "source" (that note's integer ID). Include a separate
step for the linking fact if needed. Do not give reasoning, only the quoted evidence.
If evidence is insufficient return {"answer":"UNKNOWN","steps":[]}.""",
}


def fingerprint(value):
    content = json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    return hashlib.sha256(content.encode()).hexdigest()


def metadata(size, ordered=False):
    family = FAMILIES[size]
    assets = {k: v for k, v in models.FILES.items() if k.startswith(family + '/')}
    return dict(dataset=dataio.dataset_id(), frozen=frozen.PINS, size=size,
                model=list(models.REVISIONS[family]), assets=fingerprint(assets),
                sentence_key=frozen.digest(frozen.FOLDER / 'sentences.json'),
                limits=ORDER_LIMITS if ordered else LIMITS, batch=BATCH, temperature=0, seed=0)


def jobs():
    """Build inputs from the fixed context. Only the diagnostic consults sentence labels."""
    docs, questions, original = frozen.frozen()
    key = json.loads((frozen.FOLDER / 'sentences.json').read_text())
    for scope in ('full', 'diagnostic'):
        for saved in original:
            case, ctx = questions[saved['case']], saved['context']
            if scope == 'full':
                visible = list(range(1, len(ctx) + 1))
                prompt = reader.prompt(docs, ctx, case['query'])
            else:
                if case['kind'] != 'bridge' or not set(case['gold']) <= set(ctx):
                    continue
                entries = frozen.candidates(docs, ctx)
                selected = key[case['id']]
                visible = sorted({rank for _, rank, sid, _ in entries if sid in selected})
                prompt = frozen.answer_prompt(docs, ctx, entries, selected, case['query'])
            for condition in LIMITS:
                messages = prompt if condition == 'direct' else [
                    {'role': 'system', 'content': INSTRUCTION + SCHEMA[condition]}, prompt[1]]
                row = dict(scope=scope, id=case['id'], method=saved['method'], context=ctx,
                           visible=visible, condition=condition, prompt=fingerprint(messages))
                yield row, messages


def ordered_jobs():
    """Post-hoc control. Only change the role instruction in the direct arm."""
    if ORDERED_SYSTEM == reader.SYSTEM:
        raise ValueError('Missing direct instruction')
    for row, messages in jobs():
        if row['condition'] == 'direct':
            prompt = [dict(role='system', content=ORDERED_SYSTEM), messages[1]]
            yield row | dict(condition='ordered', prompt=fingerprint(prompt)), prompt


def filename(size, ordered=False):
    return size + ('-ordered.json' if ordered else '.json')


def run(root, size, out, ordered=False):
    # Use only local, verified weights. The scoring tools never import MLX.
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    out.mkdir(exist_ok=True, parents=True)
    target = out / filename(size, ordered)
    if target.exists():
        raise FileExistsError(f'{target} exists. Choose a fresh output folder.')
    family = FAMILIES[size]
    models.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tokenizer = load(str(root / family))
    sampler = make_sampler(temp=0)
    plan = list(ordered_jobs() if ordered else jobs())
    log = dict(metadata(size, ordered), rows=[])
    part = target.with_suffix('.partial')
    if part.exists():
        raise FileExistsError(f'{part} exists. Choose a fresh output folder.')
    for n in range(0, len(plan), BATCH):
        block = plan[n:n+BATCH]
        tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                return_dict=False) for _, msg in block]
        limits = [log['limits'][r['condition']] for r, _ in block]
        response = batch_generate(model, tokenizer, tokens, sampler=sampler, max_tokens=limits)
        for (row, _), text in zip(block, response.texts, strict=True):
            log['rows'].append(row | {'raw': text})
        dataio.dump(part, log)
        print(f"{size} {len(log['rows'])}/{len(plan)}", flush=True)
    part.rename(target)


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--models', type=Path, required=True)
    cli.add_argument('--size', choices=FAMILIES, required=True)
    cli.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'citations')
    cli.add_argument('--ordered', action='store_true', help='Run only the additional ordered-citation control')
    args = cli.parse_args()
    run(args.models.expanduser().resolve(), args.size, args.out, args.ordered)
