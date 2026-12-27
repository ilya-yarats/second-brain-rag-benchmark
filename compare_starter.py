"""Optional integration test against the pinned Second Brain starter script."""
import ast
import hashlib
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

from dataio import dump, load
from search import Index

PIN = "e447d4d0c33ea5324f05c0cca3f0d77a5a8b1de7b28655cadab4e480f7521514"


def compare(source):
    content = source.read_bytes()
    if hashlib.sha256(content).hexdigest() != PIN:
        raise ValueError("Use the exact starter revision in README.md")
    docs, cases = load()
    index = Index(docs)
    paths = {k: f"1-projects/{k}.md" for k in docs}
    with TemporaryDirectory() as tmp:
        vault = Path(tmp)
        (vault / "1-projects").mkdir()
        (vault / "_system").mkdir()
        for k, note in docs.items():
            links = " ".join("[[" + v + "]]" for v in note["links"])
            (vault / paths[k]).write_text(f"# {note['title']}\n{note['body']}\n{links}\n")
        expected = {}
        entries = []
        for c in cases:
            if not c['gold']:
                continue
            entries.append(dict(id=c['id'], query=c['query'], expected_paths=[paths[x] for x in c['gold']]))
            ranking = index.logtf(c['query'])
            expected[c['id']] = (1 + min(ranking.index(k) for k in c['gold']), [paths[k] for k in ranking[:5]])
        dump(vault / "_system/retrieval-cases.json", {"cases": entries})
        (vault / "baseline.py").write_bytes(content)
        log = subprocess.check_output([sys.executable, '-I', 'baseline.py', '--vault', '.'],
                                      cwd=vault, text=True)
        observed = {i: (int(rank), ast.literal_eval(top)) for i, rank, top in
                    re.findall(r'^(\w+): rank=(\d+) top=(.*)$', log, flags=re.M)}
        mismatch = [i for i, value in expected.items() if observed.get(i) != value]
        if mismatch or set(observed) != set(expected):
            raise ValueError(f"Starter comparison failed on {mismatch}")
        print(f"{len(expected)} identical top-five lists and first relevant ranks")


if __name__ == "__main__":
    compare(Path(sys.argv[1]))
