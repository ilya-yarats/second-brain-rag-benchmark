"""Run a sealed packet offline. No scoring key or annotations are read."""
import argparse
import json
import os
import platform
from importlib.metadata import version
from pathlib import Path

import models
from nq_generation import assets
from nq_generation.infer import decode, digest, canonical
from . import CACHE


def prepare(tokenizer, family, uid, msg):
    prompt = assets.render_prompt(tokenizer, msg, family)
    bos = tokenizer.bos_token
    ids = tokenizer.encode(prompt, add_special_tokens=not (bos and prompt.startswith(bos)))
    if not 0 < len(ids) <= 4096:
        raise ValueError(f"Prompt length {uid}")
    return dict(uid=uid, grammar=False, tokens=ids, hash=digest(prompt))


def restore(path, config, batches):
    if not path.exists():
        with path.open("x") as f:
            f.write(json.dumps(config)+"\n")
        return []
    raw = path.read_bytes()
    if not raw.endswith(b"\n"):
        raise ValueError("Torn checkpoint. Preserve the log and recover whole lines separately.")
    header, *lines = raw.split(b"\n")[:-1]
    if json.loads(header) != config or len(lines) > len(batches):
        raise ValueError("Different checkpoint")
    blocks = list(map(json.loads, lines))
    for row, batch in zip(blocks, batches):
        seen = {k: r["rendered"] for k, r in row["results"].items()}
        if seen != {p["uid"]: p["hash"] for p in batch}:
            raise ValueError("Changed batch")
    return blocks


def execute(stage, root, data, dest, smoke=False):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    from mlx_lm import load
    import mlx.core as mx

    packet = json.loads((data / f"{stage}.json").read_bytes())
    lock, jobs = packet["lock"], packet["jobs"]
    if digest(jobs) != lock["inputs"] or lock["calls"] != len(jobs):
        raise ValueError("Changed requests")
    family = lock["model"]
    weights = models if family == "reader3" else assets
    weights.prepare(root, (family,), True)
    mx.random.seed(0)
    model, tok = load(str(root / family))
    warm = [prepare(tok, family, str(i), msg) for i, msg in enumerate(packet["warm"])]
    dev = decode(model, tok, warm, limit=lock["limit"])
    if smoke:
        print(canonical(dev))
        return
    inputs = [prepare(tok, family, uid, msg) for uid, msg in jobs.items()]
    inputs.sort(key=lambda item: (len(item["tokens"]), item["uid"]))
    size = lock["batch"]
    batches = [inputs[i:i+size] for i in range(0, len(inputs), size)]
    cfg = dict(stage=stage, lock=lock, weights=list(weights.REVISIONS[family]),
               rendered=digest([(p["uid"], p["hash"]) for p in inputs]),
               seed=0, decoding="greedy", os=platform.mac_ver()[0],
               device=mx.device_info()["device_name"], python=platform.python_version(),
               packages={p: version(p) for p in ("mlx", "mlx-lm", "transformers", "tokenizers")})
    dest.mkdir(parents=True, exist_ok=True)
    log = dest / f"{stage}.jsonl"
    blocks = restore(log, cfg, batches)
    for i in range(len(blocks), len(batches)):
        mx.reset_peak_memory()
        block = decode(model, tok, batches[i], limit=lock["limit"])
        with log.open("a") as f:
            f.write(json.dumps(block)+"\n")
        blocks.append(block)
        if i % 4 == 0 or i+1 == len(batches):
            print(stage, i+1, "/", len(batches), round(sum(x["elapsed_ms"] for x in blocks)/1000, 2),
                  "seconds", flush=True)
    path = dest / f"{stage}.json"
    raw = canonical(dict(config=cfg, blocks=blocks))
    if path.exists():
        if path.read_text() != raw:
            raise ValueError("Different saved run")
    else:
        with path.open("x") as f:
            f.write(raw)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=("gen3", "gen7", "verify3", "verify7"))
    ap.add_argument("--models", type=Path, required=True)
    ap.add_argument("--input", type=Path, default=CACHE)
    ap.add_argument("--out", type=Path, default=CACHE / "runs")
    ap.add_argument("--smoke", action="store_true")
    args = ap.parse_args()
    execute(args.stage, args.models.resolve(), args.input, args.out, args.smoke)
