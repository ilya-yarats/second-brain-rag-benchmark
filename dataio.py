"""The only benchmark inputs are these two fixed files."""
import hashlib
import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DATA = ROOT / "data"


def dataset_id():
    return hashlib.sha256(b"\n".join((DATA / f).read_bytes()
                                     for f in ("notes.json", "cases.json"))).hexdigest()


def dump(path, value):
    path.write_text(json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False) + "\n")


def validate(notes, cases):
    docs = {n['id']: n for n in notes}
    if len(notes) != len(docs) or len(cases) != len(set(q['id'] for q in cases)):
        raise ValueError("Duplicate ID")
    for n in notes:
        if set(n) != {'id', 'title', 'body', 'links'} or not n['title'] or not n['body']:
            raise ValueError(n['id'])
        if not set(n['links']) <= set(docs) - {n['id']} or len(set(n['links'])) != len(n['links']):
            raise ValueError(f"Invalid links in {n['id']}")
    for c in cases:
        k = c['kind']
        expected = {'bridge': 2, 'unanswerable': 0, 'direct': 1, 'paraphrase': 1, 'conflict': 1}[k]
        gold = set(c['gold'])
        if not gold <= set(docs) or len(c['gold']) != expected or len(gold) != expected:
            raise ValueError(f"Invalid evidence for {c['id']}")
        if not c['query'].strip() or not c['answer'].strip() or (c['answer'] == 'UNKNOWN') != (not gold):
            raise ValueError(c['id'])
        if gold and not any(c['answer'].casefold() in docs[x]['body'].casefold() for x in gold):
            raise ValueError(f"No matching span for {c['id']}")
        if re.search(r"\b[A-C]\d{2}\b", c['query']):
            raise ValueError(f"Document identifier in query {c['id']}")
    return docs, cases


def load():
    return validate(*(json.loads((DATA / file).read_text()) for file in ('notes.json', 'cases.json')))
