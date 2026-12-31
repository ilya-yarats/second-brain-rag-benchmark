"""Encode the full paragraph index and questions once, without access to the key."""
import argparse
from time import perf_counter

import models
from nq_200 import freeze, require

from . import CACHE, SOURCE, inputs, sha

MODEL_DIR = CACHE / "models"
CE = ("cross-encoder/ms-marco-TinyBERT-L2-v2", "81d1926f67cb8eee2c2be17ca9f793c7c3bd20cc")
ASSETS = {k: v for k, v in models.FILES.items() if k.startswith("dense/")}
ASSETS.update({
    "ce/onnx/model.onnx": (17604619, "0eac39ee56a3edf98d0beee17fa1bb368a5a1d8c8671b5afd6dd71677f8d8496"),
    "ce/tokenizer.json": (711396, "d241a60d5e8f04cc1b2b3e9ef7a4921b27bf526d9f6050ab90f9267a1f9e5c66"),
})
REVISIONS = {"dense": models.REVISIONS["dense"], "ce": CE}
BATCH = 16
THREADS = 6
LENGTH = {"dense": 256, "ce": 512}


def prepare(fetch=False):
    for name in ASSETS:
        path = MODEL_DIR / name
        if fetch and not path.exists():
            models.download(path, name, files=ASSETS, revisions=REVISIONS)
        models.verify(path, name, files=ASSETS)


def passage(doc):
    return doc["title"] + "\n" + doc["body"]


def encode(texts, family):
    import numpy as np
    import onnxruntime as ort
    from tokenizers import Tokenizer

    root = MODEL_DIR / family
    options = ort.SessionOptions()
    options.intra_op_num_threads = THREADS
    options.inter_op_num_threads = 1
    options.add_session_config_entry("session.intra_op.allow_spinning", "0")
    session = ort.InferenceSession(str(root / "onnx/model.onnx"), options,
                                   providers=["CPUExecutionProvider"])
    tokenizer = Tokenizer.from_file(str(root / "tokenizer.json"))
    tokenizer.no_padding()
    tokenizer.enable_truncation(max_length=LENGTH[family],
                                strategy="only_second" if family == "ce" else "longest_first")
    tokens = tokenizer.encode_batch(texts)
    order = sorted(range(len(texts)), key=lambda i: len(tokens[i]))
    truncated = sum(bool(item.overflowing) for item in tokens)
    result = np.empty((len(tokens), 384) if family == "dense" else (len(tokens),))
    start = perf_counter()
    for i in range(0, len(order), BATCH):
        batch = order[i:i + BATCH]
        length = len(tokens[batch[-1]])
        for j in batch:
            tokens[j].pad(length)
        ids = np.array([tokens[j].ids for j in batch], dtype=np.int64)
        mask = np.array([tokens[j].attention_mask for j in batch], dtype=np.int64)
        types = np.array([tokens[j].type_ids for j in batch], dtype=np.int64)
        values = session.run(None, dict(input_ids=ids, attention_mask=mask, token_type_ids=types))[0]
        if family == "dense":
            pooled = (values * mask[..., None]).sum(axis=1) / mask.sum(axis=1, keepdims=True)
            result[batch] = pooled / np.linalg.norm(pooled, axis=1, keepdims=True).clip(min=1e-12)
        else:
            result[batch] = values[:, 0]
        if i % 2048 == 0:
            print(f"{family}: {i}/{len(order)} length={length} time={perf_counter()-start:.1f}s",
                  flush=True)
    require(np.isfinite(result).all(), "Nonfinite inference")
    return result, truncated


def main():
    import numpy as np

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("split", choices=SOURCE)
    parser.add_argument("corpus")
    parser.add_argument("--fetch", action="store_true", help="Allow missing pinned assets to download")
    args = parser.parse_args()
    corpus, queries, hashes = inputs(args.split, args.corpus)
    prepare(args.fetch)
    folder = CACHE / args.split
    folder.mkdir(parents=True, exist_ok=True)
    records = {"inputs": hashes}
    for name, texts in (("paragraphs", [passage(corpus[p]) for p in sorted(corpus)]),
                        ("queries", [queries[q] for q in sorted(queries)])):
        path = folder / (name + ".npy")
        require(not path.exists(), f"Already encoded: {path}")
        start = perf_counter()
        values, truncated = encode(texts, "dense")
        seconds = perf_counter() - start
        with path.open("xb") as out:
            np.save(out, values, allow_pickle=False)
        records[name] = dict(seconds=round(seconds, 3), truncated=truncated, sha256=sha(path))
        print(name, records[name], flush=True)
    freeze(folder / "encoding.json", records, write=True)


if __name__ == "__main__":
    main()
