"""Offline greedy microbatches. This runner never receives the scoring key."""
import argparse
import gc
import hashlib
import json
import os
import platform
import time
from importlib.metadata import version
from pathlib import Path

import models
from . import assets

FAMILIES = {"diagnostic": "reader", "reader": "reader", "reader3": "reader3",
            "g3-smol": "g3-smol", "g3-7b": "g3-7b"}
BATCH = 6
LIMIT = 48


def canonical(obj):
    return json.dumps(obj, sort_keys=True, ensure_ascii=False, indent=2) + "\n"


def digest(obj):
    return hashlib.sha256(canonical(obj).encode()).hexdigest()


def decode(model, tok, pack, *, limit=LIMIT):
    import mlx.core as mx
    from mlx_lm.generate import BatchGenerator
    from .schema import make_processor

    mx.synchronize()
    start = time.perf_counter()
    gen = BatchGenerator(model, max_tokens=limit, stop_tokens=[[t] for t in tok.eos_token_ids],
                         prefill_batch_size=len(pack), completion_batch_size=len(pack))
    ids = gen.insert([p["tokens"][:] for p in pack],
                     logits_processors=[[make_processor(tok)] if p["grammar"] else [] for p in pack])
    mapping = dict(zip(ids, pack))
    outputs = {k: [] for k in ids}
    results = {}
    try:
        while responses := gen.next_generated():
            for r in responses:
                if r.finish_reason != "stop":
                    outputs[r.uid].append(int(r.token))
                if r.finish_reason:
                    p = mapping[r.uid]
                    tokens = outputs[r.uid]
                    results[p["uid"]] = dict(
                        raw=tok.decode(tokens), ids=tokens, stop=r.finish_reason,
                        rendered=p["hash"], prompt_n=len(p["tokens"]),
                        ms=round((time.perf_counter()-start)*1000, 3))
    finally:
        gen.close()
    mx.synchronize()
    if len(results) != len(ids):
        raise ValueError("Incomplete generation batch")
    return dict(results=results, elapsed_ms=round((time.perf_counter()-start)*1000, 3),
                peak_bytes=mx.get_peak_memory())


def run(root, data, dest, stage, smoke=False):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    import mlx.core as mx
    from mlx_lm import load

    family = FAMILIES[stage]
    weights = models if family in ("reader", "reader3") else assets
    weights.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tok = load(str(root / family))

    def prepare(uid, msg, grammar):
        raw = assets.render_prompt(tok, msg, family)
        tokens = tok.encode(raw, add_special_tokens=not (tok.bos_token and raw.startswith(tok.bos_token)))
        if not 0 < len(tokens) <= 4096:
            raise ValueError(f"Input length {uid}: {len(tokens)}")
        return dict(uid=uid, grammar=grammar, tokens=tokens, hash=digest(raw))

    dev = json.loads((data / "device-input.json").read_text())
    warm = [prepare(str(i), dev[i], False) for i in (0, 1)]
    if family in ("reader", "reader3"):
        warm.append(prepare("mask", dev[1], True))
    sample = decode(model, tok, warm)
    if smoke:
        print(canonical(sample))
        return
    requests = json.loads((data / (stage + ".json")).read_text())
    if digest(requests) != json.loads((data / "design.json").read_text())[stage]["inputs"]:
        raise ValueError("Changed inputs")
    prepared = [prepare(uid, x["messages"], x["grammar"]) for uid, x in requests.items()]
    prepared.sort(key=lambda x: (x["grammar"], len(x["tokens"]), x["uid"]))
    header = dict(stage=stage, model=list(weights.REVISIONS[family]), inputs=digest(requests),
                  rendered=digest([(p["uid"], p["hash"]) for p in prepared]), limit=LIMIT,
                  batch=BATCH, seed=0, decoding="greedy", platform=platform.mac_ver()[0],
                  python=platform.python_version(), packages={n: version(n)
                  for n in ("mlx", "mlx-lm", "transformers", "tokenizers")})
    dest.mkdir(exist_ok=True, parents=True)
    ckpt = dest / f"{stage}.jsonl"
    completed = []
    if ckpt.exists():
        raw_log = ckpt.read_bytes()
        if not raw_log.endswith(b"\n"):
            raise ValueError("Incomplete checkpoint line. Preserve the log and recover complete lines separately.")
        lines = raw_log.split(b"\n")[:-1]
        if json.loads(lines[0]) != header:
            raise ValueError("Checkpoint configuration mismatch")
        completed = [json.loads(s) for s in lines[1:]]
    else:
        ckpt.write_text(json.dumps(header) + "\n")
    blocks = []
    for masked in (False, True):
        part = [x for x in prepared if x["grammar"] == masked]
        blocks.extend(part[i:i+BATCH] for i in range(0, len(part), BATCH))
    if len(completed) > len(blocks):
        raise ValueError("Unexpected records")
    for i, batch in enumerate(blocks):
        if i >= len(completed):
            mx.reset_peak_memory()
            result = decode(model, tok, batch)
            with ckpt.open("a") as f:
                f.write(json.dumps(result, ensure_ascii=False) + "\n")
            completed.append(result)
        r = completed[i]["results"]
        if (set(r) != {p["uid"] for p in batch} or
                        any(r[p["uid"]]["rendered"] != p["hash"] for p in batch)):
            raise ValueError("Checkpoint input mismatch")
        if i % 5 == 0 or i+1 == len(blocks):
            print(stage, i+1, "/", len(blocks), round(sum(b["elapsed_ms"] for b in completed)/1000, 2),
                  "seconds", flush=True)
    result = dict(config=header, blocks=completed)
    output = dest / (stage + ".json")
    if output.exists() and json.loads(output.read_text()) != result:
        raise ValueError("Preserve the original run")
    output.write_text(canonical(result))
    del model, tok
    gc.collect()
    mx.clear_cache()


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=FAMILIES)
    ap.add_argument("--models", required=True, type=Path)
    ap.add_argument("--input", type=Path, default=Path("run/g3"))
    ap.add_argument("--out", type=Path, default=Path("run/g3/checkpoints"))
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    run(args.models.resolve(), args.input, args.out, args.stage, args.smoke)
