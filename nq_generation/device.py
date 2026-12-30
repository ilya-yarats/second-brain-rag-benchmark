"""Portable offline paired device measurement. Use the same public messages on both Macs."""
import argparse
import hashlib
import json
import os
import platform
import statistics
import subprocess
import time
from importlib.metadata import version
from pathlib import Path

from models import prepare


def sha(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


def system(*args):
    return subprocess.check_output(args, text=True).strip()


def measure(root, messages):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1")
    import mlx.core as mx
    from mlx_lm import generate, load
    from mlx_lm.sample_utils import make_sampler
    import gc

    families = ("reader", "reader3")
    prepare(root, families, check_only=True)
    result = dict(chip=system("sysctl", "-n", "machdep.cpu.brand_string"),
                  ram=int(system("sysctl", "-n", "hw.memsize")), os=platform.mac_ver()[0],
                  python=platform.python_version(), power=system("pmset", "-g", "batt").splitlines()[0],
                  packages={k: version(k) for k in ("mlx", "mlx-lm", "transformers")},
                  messages=sha(messages), swap_before=system("sysctl", "-n", "vm.swapusage"),
                  runs={k: [] for k in families})
    sampler = make_sampler(temp=0)
    for rep in range(3):
        for family in families[::(-1 if rep % 2 else 1)]:
            mx.random.seed(0)
            model, tok = load(str(root / family))
            prompts = [tok.apply_chat_template(m, tokenize=False, add_generation_prompt=True)
                       for m in messages]
            mx.reset_peak_memory()
            outputs, times = [], []
            for j in [0, 1, *range(12)]:
                start = time.perf_counter()
                out = generate(model, tok, prompt=prompts[j], sampler=sampler,
                               max_tokens=48, verbose=False)
                mx.synchronize()
                times.append(round(1000*(time.perf_counter() - start), 3))
                outputs.append(out)
            row = dict(ms=times[2:], batch_ms=round(sum(times[2:]), 3),
                       peak=mx.get_peak_memory(), raw=sha(outputs[2:]),
                       tokens=sha([tok.encode(o) for o in outputs[2:]]),
                       rendered=sha(prompts))
            result["runs"][family].append(row)
            print(family, rep+1, row["batch_ms"], row["raw"][:10], flush=True)
            del model, tok
            gc.collect()
            mx.clear_cache()
    result["swap_after"] = system("sysctl", "-n", "vm.swapusage")
    return result


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--models", type=Path, required=True)
    ap.add_argument("--input", type=Path, required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()
    if args.out.exists():
        ap.error("Use a new output path")
    rows = measure(args.models.resolve(), json.loads(args.input.read_text()))
    args.out.write_text(json.dumps(rows, indent=2, sort_keys=True)+"\n")
