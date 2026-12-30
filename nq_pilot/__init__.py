"""Local, isolated evidence pilot. Replaying a run needs only Python 3.11."""

import hashlib
import json
import re
import unicodedata
from pathlib import Path

RESULTS = Path(__file__).resolve().parents[1] / "results" / "nq_pilot"


def digest(text):
    return hashlib.sha256(text.encode()).hexdigest()


def normalized(text):
    return " ".join(re.findall(r"\w+", unicodedata.normalize("NFC", text).casefold()))


def contains(text, part):
    return f" {normalized(part)} " in f" {normalized(text)} "


def read(name):
    return json.loads((RESULTS / name).read_text(encoding="utf8"))


def render(obj):
    return json.dumps(obj, ensure_ascii=False, indent=2, sort_keys=True) + "\n"


def save(path, obj):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(render(obj), encoding="utf8")
