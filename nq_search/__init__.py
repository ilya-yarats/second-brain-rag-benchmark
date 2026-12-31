"""Label-free retrieval for the two Series 2 search comparisons."""
import hashlib
from pathlib import Path

from nq_200 import ROOT, load, require

OUT = ROOT / "results/nq_search"
CACHE = ROOT / "run/v2/search"
SOURCE = {"dev": ROOT / "results/nq_quote", "final": ROOT / "results/nq_final"}


def sha(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def inputs(split, corpus_path):
    source = SOURCE[split]
    index = load(source / "index.json")
    files = {"corpus": Path(corpus_path).resolve(), "queries": source / "queries.json"}
    hashes = {name: sha(path) for name, path in files.items()}
    for name, digest in hashes.items():
        require(digest == index[name + "_sha256"], f"{split} {name} drift")
    corpus = load(files["corpus"])
    queries = load(files["queries"])
    require(len(corpus) == index["paragraphs"], "Incomplete index")
    require(all(isinstance(q, str) and q.strip() for q in queries.values()), "Bad query")
    return corpus, queries, hashes
