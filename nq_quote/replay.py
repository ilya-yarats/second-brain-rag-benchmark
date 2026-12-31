"""Reconstruct the four stages from public packets and immutable raw results."""
import argparse
import json
import math
import os
from pathlib import Path

import models
from nq_200 import fingerprint, freeze, load, require
from nq_generation import assets
from . import CACHE, OUT
from .protocol import BATCH, LIMITS, MODELS, generation, verification


def read_run(stage, partial):
    path = OUT / f"{stage}.json"
    if path.exists():
        data = load(path)
        return data["config"], data["blocks"], False
    if not partial:
        raise FileNotFoundError(path)
    log = CACHE / "runs" / f"{stage}.jsonl"
    if not log.exists():
        return None, [], True
    lines = log.read_bytes().split(b"\n")[:-1]
    if not lines:
        return None, [], True
    return json.loads(lines[0]), [json.loads(line) for line in lines[1:]], True


def verify_stage(stage, packet, index, partial=False):
    config, blocks, incomplete = read_run(stage, partial)
    if config is None:
        return {}
    family = MODELS[stage]
    lock = dict(model=family, limit=LIMITS[stage], batch=BATCH, inputs=fingerprint(packet),
                mapping=fingerprint(index), calls=len(packet), assignments=len(index))
    freeze(OUT / f"{stage}-lock.json", lock)
    return validate_run(stage, packet, lock, config, blocks, incomplete)


def validate_run(stage, packet, lock, config, blocks, incomplete=False):
    """Check the shared offline runner's archive against an independently rebuilt lock."""
    family = lock["model"]
    revisions = models.REVISIONS | assets.REVISIONS
    require(config["lock"] == lock and config["stage"] == stage and config["seed"] == 0 and
            config["weights"] == list(revisions[family]) and config["decoding"] == "greedy",
            "Run configuration drift")
    rows = {}
    for block in blocks:
        size = len(block["results"])
        elapsed = block["elapsed_ms"]
        require(0 < size <= BATCH and math.isfinite(elapsed) and elapsed > 0
                and block["peak_bytes"] > 0, "Bad batch")
        for uid, r in block["results"].items():
            require(uid in packet and uid not in rows, "Unknown or duplicate result")
            require(0 < r["prompt_n"] <= 4096 and 0 <= r["ms"] <= elapsed and
                    isinstance(r["raw"], str) and len(r["ids"]) <= lock["limit"] and
                    all(type(i) is int and i >= 0 for i in r["ids"]) and
                    (r["stop"] == "stop" or r["stop"] == "length" and
                     len(r["ids"]) == lock["limit"]), "Bad output or stop")
            rows[uid] = r
    if not incomplete:
        require(rows.keys() == packet.keys(), "Incomplete stage")
        order = sorted(rows, key=lambda u: (rows[u]["prompt_n"], u))
        require(config["rendered"] == fingerprint([(u, rows[u]["rendered"]) for u in order]),
                "Changed template hashes")
        require([set(block["results"]) for block in blocks] ==
                [set(order[i:i+BATCH]) for i in range(0, len(order), BATCH)], "Changed batching")
    return rows


def observations(model, partial=False, with_judge=True):
    stage = "gen" + model[0]
    prompts, index = generation(model)
    generated = verify_stage(stage, prompts, index, partial)
    requests, links, parsed = verification(model, index, generated)
    checked = {}
    if with_judge:
        require(not partial, "Judge needs a complete generation")
        freeze(OUT / f"parsed-{model}.json", parsed)
        checked = verify_stage("verify" + model[0], requests, links)
    return generated, parsed, checked


def tokens(stage, root):
    """Optional, requires the local tokenizers but no inference."""
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    family = MODELS[stage]
    packet, index = generation(stage[-1]+"b")
    if stage.startswith("verify"):
        generated = verify_stage("gen"+stage[-1], packet, index)
        packet, index, _ = verification(stage[-1]+"b", index, generated)
    output = verify_stage(stage, packet, index)
    check_tokens(root, family, stage, packet, output)


def check_tokens(root, family, stage, packet, output):
    from mlx_lm.utils import load_tokenizer
    from .infer import prepare
    tok = load_tokenizer(str((root / family).resolve()))
    for uid, msg in packet.items():
        p, r = prepare(tok, family, uid, msg), output[uid]
        require(r["rendered"] == p["hash"] and len(p["tokens"]) == r["prompt_n"] and
                tok.decode(r["ids"]) == r["raw"], "Token mismatch")
    print(stage, len(output), "matching prompts and decoded token streams")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=MODELS)
    ap.add_argument("--models", type=Path, required=True)
    args = ap.parse_args()
    tokens(args.stage, args.models)
