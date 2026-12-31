"""Build the input lock, run one offline stage or check archived tokens."""
import argparse
import os
from pathlib import Path

from nq_200 import fingerprint, freeze, load, require
from nq_quote.infer import execute
from nq_quote.replay import check_tokens
from . import CACHE, OUT
from .design import STAGES, outputs, seal, source, stage_inputs


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("stage", choices=STAGES)
    p.add_argument("--models", type=Path)
    p.add_argument("--out", type=Path, default=CACHE / "runs")
    opt = p.add_mutually_exclusive_group(required=True)
    opt.add_argument("--prepare", action="store_true")
    opt.add_argument("--infer", action="store_true")
    opt.add_argument("--archive", action="store_true")
    opt.add_argument("--tokens", action="store_true")
    args = p.parse_args()
    stage = args.stage
    if (args.infer or args.tokens) and not args.models:
        p.error("Provide the local --models directory")
    if args.infer:
        config = load(CACHE / f"{stage}.json")
        freeze(OUT / f"{stage}-lock.json", config["lock"])
        require(fingerprint(config["jobs"]) == config["lock"]["inputs"], "Packet drift")
        execute(stage, args.models.resolve(), CACHE, args.out)
        return
    jobs, links = stage_inputs(stage, source(stage[-1]+"b"))
    if args.prepare:
        seal(stage, jobs, links)
        return
    if args.archive:
        from .design import lock_for, validate_run
        data = load(args.out.resolve() / f"{stage}.json")
        lock = lock_for(stage, jobs, links)
        freeze(OUT / f"{stage}-lock.json", lock)
        validate_run(stage, jobs, lock, data["config"], data["blocks"])
        freeze(OUT / f"{stage}.json", data, True)
    results = outputs(stage, jobs, links)
    if args.tokens:
        os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1",
                          TOKENIZERS_PARALLELISM="false")
        check_tokens(args.models.resolve(), STAGES[stage], stage, jobs, results)
    print(stage, len(results), "checked")


if __name__ == "__main__":
    main()
