"""Optional offline token-level verification without loading model weights."""
import argparse
import os
from pathlib import Path

from nq_200 import require, fingerprint
from .assets import render_prompt
from .audit import observations
from .design import STAGES, requests


def verify(stage, root):
    os.environ.update(HF_HUB_OFFLINE="1", TRANSFORMERS_OFFLINE="1", TOKENIZERS_PARALLELISM="false")
    from mlx_lm.utils import load_tokenizer
    family = STAGES[stage]
    tokenizer = load_tokenizer(str((root / family).resolve()))
    packets, mapping = requests(stage)
    output = observations(stage, packets, mapping)
    for uid, row in output.items():
        chat = render_prompt(tokenizer, packets[uid]["messages"], family)
        require(row["rendered"] == fingerprint(chat), "Changed native template")
        bos = tokenizer.bos_token
        tokens = tokenizer.encode(chat, add_special_tokens=not (bos and chat.startswith(bos)))
        require(len(tokens) == row["prompt_n"], "Changed input token count")
        require(tokenizer.decode(row["ids"]) == row["raw"], "Token mismatch")
    print(stage, len(output), "matching prompts and decoded token streams")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=STAGES)
    ap.add_argument("--models", type=Path, required=True)
    args = ap.parse_args()
    verify(args.stage, args.models)
