"""Run the same frozen local reader on each context. Labels stay outside the prompt."""
import argparse
import json
import re
import time
from pathlib import Path

from dataio import ROOT, dataset_id, dump, load
from search import methods

SYSTEM = """Answer a question from the supplied notes only. Prefer current rules over retired rules.
Copy the shortest exact answer span, including units if applicable. Do not explain.
Cite the number of the supporting note in square brackets. Cite both numbers if a link
between two notes is needed. If evidence is insufficient, output UNKNOWN with no citation.
Example formats:
cobalt blue [2]
12 metres [3] [1]
UNKNOWN"""


def prompt(docs, context, question):
    snippets = [f"[{i}] {docs[k]['title']}\n{docs[k]['body']}" for i, k in enumerate(context, 1)]
    return [{"role": "system", "content": SYSTEM},
            {"role": "user", "content": "\n\n".join(snippets + ["Question: " + question])}]


def parse(output, context):
    ids = re.findall(r"\[(\d+)\]", output)
    cited = [context[int(i)-1] if 0 < int(i) <= len(context) else 'INVALID' for i in ids]
    return re.sub(r"\[\d+\]", "", output).strip(), set(cited)


def main():
    from mlx_lm import load as load_model, generate
    from mlx_lm.sample_utils import make_sampler
    import mlx.core as mx
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", type=Path, required=True)
    ap.add_argument("--out", type=Path, default=ROOT / "run")
    args = ap.parse_args()
    docs, cases = load()
    args.out.mkdir(exist_ok=True, parents=True)
    variants = methods(docs, args.models / "dense")
    mx.random.seed(0)
    model, tokenizer = load_model(str(args.models / "reader"))
    sampler = make_sampler(temp=0)
    def run(msg):
        text = tokenizer.apply_chat_template(msg, tokenize=False, add_generation_prompt=True)
        return generate(model, tokenizer, prompt=text, max_tokens=32, sampler=sampler, verbose=False)
    run([{"role": "user", "content": "Say ready."}])
    meta = {"dataset": dataset_id(), "results": []}
    for i, case in enumerate(cases):
        # Alternate which system is measured first to limit order effects.
        for name in (('bm25', 'graph_fusion') if i % 2 == 0 else ('graph_fusion', 'bm25')):
            context = variants[name](case['query'])[:5]
            messages = prompt(docs, context, case['query'])
            start = time.perf_counter_ns()
            raw = run(messages)
            elapsed = (time.perf_counter_ns() - start) / 1e6
            meta['results'].append(dict(case=case['id'], method=name, context=context,
                                        output=raw, ms=round(elapsed, 3)))
        if (i + 1) % 6 == 0:
            print(i + 1, "of", len(cases), flush=True)
            dump(args.out / "answers.json", meta)
    dump(args.out / "answers.json", meta)


if __name__ == "__main__":
    main()
