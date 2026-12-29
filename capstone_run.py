"""Experiment 13. Retrieve once, generate two drafts, then apply paired policies offline."""
import argparse
from itertools import chain
import json
import os
from pathlib import Path
import random
from time import perf_counter_ns

import capstone as policy
from citation_run import fingerprint
import dataio
import models
from passage_run import digest
from report import require
from search import Index

OUT = dataio.ROOT / 'results' / 'capstone'
DATA = dataio.DATA / 'capstone.json'
PIN = DATA.with_suffix('.sha256')
BATCH = 8
LIMIT = 32
KINDS = dict(single=50, linked=50, dated=40, missing=30, conflict=30)


def unpack(packs):
    """Shuffle once before assigning independent opaque query and note identifiers."""
    rng = random.Random(13013)
    items = list(chain.from_iterable(packs))
    rng.shuffle(items)
    indices = [(i, j) for i, item in enumerate(items) for j, _ in enumerate(item['docs'])]
    rng.shuffle(indices)
    ids = {key: f'd{k:03}' for k, key in enumerate(indices, 1)}
    docs = {ids[i, j]: items[i]['docs'][j] for i, j in indices}
    questions, labels = [], {}
    for i, item in enumerate(items):
        qid = f'q{i+1:03}'
        questions.append(dict(id=qid, query=item['query']))
        labels[qid] = dict(kind=item['kind'], theme=item['theme'], answer=item['answer'],
                           gold=sorted(ids[i, j] for j in item['gold']))
    return dict(docs=docs, questions=questions, labels=labels)


def fixture():
    require(digest(DATA) == PIN.read_text().strip(), 'Changed data')
    packed = json.loads(DATA.read_text())
    docs = packed['docs']
    questions = packed['questions']
    require(list(docs) == [f'd{i:03}' for i in range(1, 451)], 'Document inventory')
    require(all(set(d) == {'title', 'body'} and all(d.values()) for d in docs.values()), 'Fields')
    require([q['id'] for q in questions] == [f'q{i:03}' for i in range(1, 201)], 'Question IDs')
    require(all(set(q) == {'id', 'query'} for q in questions), 'Prompt inputs')
    require(len({q['query'].casefold() for q in questions}) == 200, 'Repeated query')
    return docs, questions


def metadata():
    assets = {k: v for k, v in models.FILES.items() if k.startswith('reader3/')}
    return dict(experiment=13, digest=digest(DATA), model=list(models.REVISIONS['reader3']),
                assets=fingerprint(assets), temperature=0, seed=0, batch=BATCH, max_tokens=LIMIT)


def search_index(docs):
    return Index({k: d | dict(links=[]) for k, d in docs.items()})


def request(index, docs, q):
    query = q['query']
    context = index.bm25(query)[:5]
    plan = policy.prepare(docs, context, query)
    base, prepared, lookup = policy.prompts(docs, context, query, plan)
    spec = dict(id=q['id'], context=context, visible=plan['visible'], lookup=lookup,
                base_prompt=fingerprint(base), prepared_prompt=fingerprint(prepared) if prepared else None)
    return spec, plan, base, prepared


def elapsed(t):
    return perf_counter_ns() - t


def encode(tok, msgs):
    return [tok.apply_chat_template(m, tokenize=True, add_generation_prompt=True,
                                    return_dict=False) for m in msgs]


def margins(model, tok, msgs):
    """Right-pad the masked report prompts and read the logits at the last real token."""
    import mlx.core as mx
    yes, no = [tok.encode(c, add_special_tokens=False) for c in 'YN']
    require(len(yes) == len(no) == 1 and yes != no, 'Not single tokens')
    tokens = encode(tok, msgs)
    width = max(map(len, tokens))
    x = mx.array([t + [0] * (width-len(t)) for t in tokens])
    ends = mx.array([len(t)-1 for t in tokens])
    last = model.model(x)[mx.arange(len(tokens)), ends]
    logits = (model.model.embed_tokens.as_linear(last) if model.args.tie_word_embeddings
              else model.lm_head(last))
    return logits[:, [yes[0], no[0]]].astype(mx.float32).tolist()


def generate(root, out):
    for k, v in dict(HF_HUB_OFFLINE='1', TRANSFORMERS_OFFLINE='1', HF_HUB_DISABLE_TELEMETRY='1',
                     TOKENIZERS_PARALLELISM='false').items():
        os.environ[k] = v
    import mlx.core as mx
    from mlx_lm import load
    from mlx_lm.generate import batch_generate
    from mlx_lm.sample_utils import make_sampler

    out.mkdir(parents=True, exist_ok=True)
    dest = out / 'raw.json'
    part = dest.with_suffix('.partial')
    if dest.exists() or part.exists():
        raise FileExistsError('Use a fresh output folder')
    docs, questions = fixture()
    models.prepare(root, ('reader3',), True)
    mx.random.seed(0)
    model, tok = load(str(root / 'reader3'))
    sampler = make_sampler(temp=0)

    def batch(msgs):
        tokens = encode(tok, msgs)
        reply = batch_generate(model, tok, tokens, sampler=sampler, max_tokens=[LIMIT]*len(tokens))
        mx.synchronize()
        return reply.texts

    batch([[dict(role='user', content='Say ready.')]])
    index = search_index(docs)
    log = dict(config=metadata(), rows=[], probes=[], batches=[])
    probes = {}
    for start in range(0, len(questions), BATCH):
        block = questions[start:start+BATCH]
        t = perf_counter_ns()
        jobs = [request(index, docs, q) for q in block]
        timing = dict(first=block[0]['id'], setup_ns=elapsed(t))
        first = 2 if (start//BATCH) % 2 == 0 else 3
        for pos in (first, 5-first):
            key = 'base' if pos == 2 else 'prepared'
            eligible = [j for j in jobs if j[pos]]
            t = perf_counter_ns()
            outputs = batch([job[pos] for job in eligible]) if eligible else []
            timing[key+'_ns'] = elapsed(t)
            for job, text in zip(eligible, outputs, strict=True):
                job[0][key] = text
        t = perf_counter_ns()
        for q, (spec, plan, *_rest) in zip(block, jobs, strict=True):
            spec.setdefault('prepared', None)
            _, masked = policy.decide(docs, spec['context'], q['query'], spec['base'],
                                      spec['prepared'], plan, spec['lookup'])
            for msg in masked:
                probes[fingerprint(msg)] = msg
            log['rows'].append(spec)
        timing['policy_ns'] = elapsed(t)
        log['batches'].append(timing)
        dataio.dump(part, log)
        print('Drafts', len(log['rows']), '/', len(questions), flush=True)
    stack = list(probes.items())
    t = perf_counter_ns()
    for start in range(0, len(stack), BATCH):
        block = stack[start:start+BATCH]
        answers = margins(model, tok, [m for _, m in block])
        for (fp, _), (y, n) in zip(block, answers, strict=True):
            log['probes'].append(dict(prompt=fp, yes=y, no=n))
    log['probe_ns'] = elapsed(t)
    print('Additional masked probes', len(log['probes']), flush=True)
    dataio.dump(part, log)
    part.rename(dest)


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--models', type=Path, required=True)
    ap.add_argument('--out', type=Path, default=dataio.ROOT / 'run' / 'capstone')
    args = ap.parse_args()
    generate(args.models.expanduser().resolve(), args.out)
