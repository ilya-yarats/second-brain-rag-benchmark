"""Offline follow-up. Replay both saved top fives, then select sentences and answer."""
import argparse
import hashlib
import json
import re
import string
from pathlib import Path
from time import perf_counter_ns

import dataio
import models
import reader

ROOT = dataio.ROOT
FOLDER = ROOT / 'results' / 'extraction'
PINS = {
    'answers': 'e903447d85f63424f3cddb25f798f6e443c0e7874cbe537e78bda79ced44f1e8',
    'retrieval': '2fe20290fcb83cacec1ac05f6c8ba1d565490cd26ed91a03a16195608851a8c4',
}
METHODS = ('bm25', 'graph_fusion')
SELECT = """Select the smallest set of sentences needed to answer the question from the notes.
Use current rules, not retired ones. If the question requires a link, select BOTH the
sentence that identifies the link and the sentence that gives the final fact.
Each sentence has a unique letter. Return ONLY its bracketed letter, or several
bracketed letters separated by spaces. If evidence is insufficient return UNKNOWN.
Example formats:
[C]
[B] [H]
UNKNOWN"""


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def frozen():
    docs, cases = dataio.load()
    logs = {}
    for name, pin in PINS.items():
        path = ROOT / 'results' / (name + '.json')
        if digest(path) != pin:
            raise ValueError(f'Changed frozen {name}')
        logs[name] = json.loads(path.read_text())
        if logs[name]['dataset'] != dataio.dataset_id():
            raise ValueError('Changed data')
    original = logs['answers']['results']
    expected = {(q['id'], m) for q in cases for m in METHODS}
    for row in original:
        i, m = row['case'], row['method']
        expected.remove((i, m))
        if logs['retrieval']['rankings'][m][i][:5] != row['context']:
            raise ValueError('Changed rankings')
    if expected:
        raise ValueError('Missing rows')
    return docs, {c['id']: c for c in cases}, original


def sentences(doc):
    return re.split(r'(?<=[.!?])\s+', doc['body'].strip())


def candidates(docs, context):
    """Letter, original rank, stable sentence ID, verbatim sentence, in context order."""
    entries = []
    for rank, key in enumerate(context, 1):
        for number, sentence in enumerate(sentences(docs[key]), 1):
            entries.append((string.ascii_uppercase[len(entries)], rank, f'{key}.{number}', sentence))
    return entries


def select_prompt(docs, context, entries, question):
    groups = []
    for rank, key in enumerate(context, 1):
        lines = [f'[{a}] {s}' for a, r, _, s in entries if r == rank]
        groups.append('\n'.join([docs[key]['title'], *lines]))
    return [{'role': 'system', 'content': SELECT},
            {'role': 'user', 'content': '\n\n'.join(groups + ['Question: ' + question])}]


def decode(raw, entries):
    lookup = {a: key for a, _, key, _ in entries}
    text = raw.strip()
    if text == 'UNKNOWN':
        return [], 'unknown'
    if not re.fullmatch(r'\[[A-Z]\](?:\s*\[[A-Z]\])*', text):
        return [], 'format'
    labels = re.findall(r'\[([A-Z])\]', text)
    if any(a not in lookup for a in labels):
        return [], 'unknown_letter'
    return [key for a, _, key, _ in entries if a in labels], 'selected'


def answer_prompt(docs, context, entries, selected, question):
    """Keep each selected title and original rank. Never insert labels or extractor prose."""
    groups = {}
    for _, rank, key, sentence in entries:
        if key in selected:
            groups.setdefault(rank, []).append(sentence)
    snippets = [f"[{rank}] {docs[context[rank-1]]['title']}\n" + " ".join(parts)
                for rank, parts in groups.items()]
    return [{'role': 'system', 'content': reader.SYSTEM},
            {'role': 'user', 'content': '\n\n'.join(snippets + ['Question: ' + question])}]


def local_reader(path):
    from mlx_lm import load, generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    for name in models.FILES:
        if name.startswith('reader/'):
            models.verify(path / name, name)
    mx.random.seed(0)
    model, tokenizer = load(str(path / 'reader'))
    sampler = make_sampler(temp=0)

    def run(messages):
        start = perf_counter_ns()
        text = tokenizer.apply_chat_template(messages, tokenize=False, add_generation_prompt=True)
        result = generate(model, tokenizer, prompt=text, max_tokens=32, sampler=sampler, verbose=False)
        return {'raw': result, 'ms': round((perf_counter_ns() - start) / 1e6, 3)}
    run([{'role': 'user', 'content': 'Say ready.'}])
    return run


def experiment(run, docs, context, question, first):
    entries = candidates(docs, context)
    # Alternate control and intervention across successive pairs.
    def control():
        return run(reader.prompt(docs, context, question))
    if first:
        direct = control()
    selection = run(select_prompt(docs, context, entries, question))
    ids, status = decode(selection['raw'], entries)
    response = run(answer_prompt(docs, context, entries, ids, question))
    if not first:
        direct = control()
    return dict(direct=direct, extraction=selection, status=status, selected=ids, response=response)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--models', required=True, type=Path)
    parser.add_argument('--out', type=Path, default=ROOT / 'run' / 'extraction')
    parser.add_argument('--diagnostic-key', type=Path,
                        help='Separate, label-assisted diagnostic. Never used by the measured system.')
    args = parser.parse_args()
    docs, cases, baseline = frozen()
    target = 'diagnostic' if args.diagnostic_key else 'run'
    args.out.mkdir(parents=True, exist_ok=True)
    output = args.out / (target + '.json')
    if output.exists():
        parser.error(f'{output} exists. Use a fresh output folder.')
    rows = []
    values = dict(dataset=dataio.dataset_id(), frozen=PINS, model=models.REVISIONS['reader'],
                  tokens=32, temperature=0, seed=0, program=digest(Path(__file__)), rows=rows)
    if args.diagnostic_key:
        key = json.loads(args.diagnostic_key.read_text())
        values['key'] = digest(args.diagnostic_key)
    run = local_reader(args.models)
    for n, saved in enumerate(baseline):
        i, context = saved['case'], saved['context']
        question = cases[i]['query']
        row = {k: saved[k] for k in ('case', 'method', 'context')}
        if args.diagnostic_key:
            if not key[i] or not set(cases[i]['gold']) <= set(context):
                continue
            entries = candidates(docs, context)
            row['response'] = run(answer_prompt(docs, context, entries, key[i], question))
        else:
            row.update(experiment(run, docs, context, question, n % 2 == 0))
        rows.append(row)
        if len(rows) % 12 == 0:
            print(target, len(rows), 'rows', flush=True)
            dataio.dump(output.with_suffix('.partial'), values)
    dataio.dump(output, values)
    output.with_suffix('.partial').unlink(missing_ok=True)
    print(target, 'completed', len(rows), flush=True)


if __name__ == '__main__':
    main()
