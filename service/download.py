"""Fetch the extractive reader once. No downloads happen during API startup."""

import argparse
from pathlib import Path

from models import download, verify

REVISIONS = {
    "qa": ("onnx-community/tinyroberta-squad2-ONNX", "7c9f69b7e6228375169a4553bcfa6639152e3a69"),
}
FILES = {
    "qa/onnx/model_quantized.onnx": (
        82141214,
        "4db70e7a019e32bf652fb9d30a5c24d18b6949fae2f1dd00d9fe6d43052b77cd",
    ),
    "qa/tokenizer.json": (
        3558647,
        "7b62d797c95d1563d3467f48daad0eca3e150f2d587e7e687b557c9ef1b25473",
    ),
}


def prepare(root, *, fetch=False):
    for name in FILES:
        path = root / name
        if fetch and not path.exists():
            download(path, name, files=FILES, revisions=REVISIONS)
        else:
            verify(path, name, files=FILES)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--models", type=Path, default=Path("models"))
    parser.add_argument("--check-only", action="store_true")
    args = parser.parse_args()
    prepare(args.models, fetch=not args.check_only)
    print("Verified the TinyRoBERTa reader and tokenizer.")
