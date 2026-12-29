"""Exploratory 3B check. Rank identical masked prompts before applying a binary cutoff."""
import argparse
import json
import math
from pathlib import Path

import dataio
import meaning_run as run
import models
from report import require

NAME = '3B-margins.json'


def metadata():
    return run.metadata('3B') | dict(probe='Y vs N', limits=dict(next_token=1))


def generate(root, out):
    import mlx.core as mx
    from mlx_lm import load

    out.mkdir(parents=True, exist_ok=True)
    dest = out / NAME
    part = dest.with_suffix('.partial')
    if dest.exists() or part.exists():
        raise FileExistsError('Choose a fresh output directory')
    family = run.prior.FAMILIES['3B']
    models.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tokenizer = load(str(root / family))
    yes, no = [tokenizer.encode(c, add_special_tokens=False) for c in ('Y', 'N')]
    require(len(yes) == len(no) == 1 and yes != no, 'Expected single distinct tokens')
    plan = run.jobs()[480:]
    log = metadata() | dict(rows=[])
    batch = run.prior.BATCH
    for start in range(0, len(plan), batch):
        block = plan[start:start+batch]
        tokens = [tokenizer.apply_chat_template(msg, tokenize=True, add_generation_prompt=True,
                                                return_dict=False) for _, msg in block]
        width = max(map(len, tokens))
        # With causal attention, right padding cannot influence the last real token.
        inputs = mx.array([t + [0] * (width-len(t)) for t in tokens])
        end = mx.array([len(t)-1 for t in tokens])
        last = model.model(inputs)[mx.arange(len(tokens)), end]
        logits = (model.model.embed_tokens.as_linear(last) if model.args.tie_word_embeddings
                  else model.lm_head(last))
        scores = logits[:, [yes[0], no[0]]].astype(mx.float32).tolist()
        for (fp, _), (y, n) in zip(block, scores, strict=True):
            log['rows'].append(dict(prompt=fp, yes=y, no=n))
        dataio.dump(part, log)
        print(f"3B next token {len(log['rows'])}/{len(plan)}", flush=True)
    part.rename(dest)


def margins(folder):
    data = json.loads((folder / NAME).read_text())
    rows = data.pop('rows')
    require(data == metadata() and len(rows) == 128, 'Changed probe')
    result = {}
    for (fp, _), item in zip(run.jobs()[480:], rows, strict=True):
        require(set(item) == {'prompt', 'yes', 'no'} and item['prompt'] == fp and
                all(type(item[k]) is float and math.isfinite(item[k]) for k in ('yes', 'no')),
                'Unexpected masked prompt or score')
        result[fp] = item['yes'] - item['no']
    return result


def cutoff(training, held):
    """One scalar per held-out question, estimated from other canonical prompts only."""
    examples = [(value, label) for (i, field, label), value in training.items()
                if i != held and field in ('first', 'plain')]
    require(len(examples) == 60, 'Training must use 15 other questions')
    unique = sorted({v for v, _ in examples})
    options = [0, unique[0]-1, unique[-1]+1, *[(a+b)/2 for a, b in zip(unique, unique[1:])]]

    def quality(t):
        return sum((v > t) == label for v, label in examples), -abs(t), t

    return max(options, key=quality)


def diagnostic(row, scores, thresholds):
    threshold = thresholds[row['id']]
    values = [scores[fp] for fp in row['parts']]
    choices = ['Y' if val > threshold else 'N' for val in values]
    return dict(threshold=threshold, values=values, choices=choices,
                decision=run.combine(row['text'], row['facts'], choices))


def audit(rows, scores):
    import meaning_score as score

    by_subject = {}
    replies = {}
    for row in rows:
        if row['order'] != 'original':
            continue
        for j, fp in enumerate(row['parts']):
            key = (row['id'], row['wording'] if j else 'first', score.APPLIES[row['variant']][j])
            require(by_subject.setdefault(key, scores[fp]) == scores[fp], 'Inconsistent subject')
            replies[fp] = row['raw']['3B']['parts'][j].strip()
    require(len(by_subject) == len(replies) == len(scores) == 128, 'Incomplete margins')
    ids = sorted({i for i, _, _ in by_subject})
    thresholds = {i: cutoff(by_subject, i) for i in ids}
    ranking = {}
    for w in ('first', *run.WORDS):
        gaps = {i: by_subject[i, w, True] - by_subject[i, w, False] for i in ids}
        ranking[w] = dict(positive=sum(v > 0 for v in gaps.values()),
                          tied=sum(v == 0 for v in gaps.values()), gaps=gaps)
    adjusted = []
    for row in rows:
        label = diagnostic(row, scores, thresholds)['decision']
        adjusted.append(row | dict(decisions={'adjusted': label}))
    groups = score.grouped(adjusted)
    stats = {w: score.summary(groups, 'adjusted', w) for w in run.WORDS}
    different = [fp for fp in replies if replies[fp] != ('Y' if scores[fp] > 0 else 'N')]
    return dict(ranking=ranking, thresholds=thresholds, zero_vs_generated=different, scores=stats)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'meaning')
    args = parser.parse_args()
    generate(args.models.expanduser().resolve(), args.out)
