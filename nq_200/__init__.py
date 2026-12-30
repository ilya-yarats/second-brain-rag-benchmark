"""Series 2. Shared definitions for the paired NQ experiment."""
import json
import re
import unicodedata
from pathlib import Path

from nq_pilot import digest, render

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "results/nq_200"
CACHE = ROOT / "run/nq200"
QUOTAS = {"lower": 40, "clear": 120, "null": 40}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def load(name):
    return json.loads((OUT / name).read_text(encoding="utf8"))


def freeze(path, obj, write=False):
    body = render(obj)
    if write and not path.exists():
        path.parent.mkdir(exist_ok=True, parents=True)
        with path.open("x", encoding="utf8") as f:
            f.write(body)
    require(path.read_text(encoding="utf8") == body, f"Artifact drift: {path.name}")


def terms(text):
    clean = unicodedata.normalize("NFC", text).casefold().replace("−", "-")
    return re.findall(r"(?<!\w)[+-]?\d+(?:[.,]\d+)*|\w+|[%°$€£+/-]", clean)


def norm(text):
    return " ".join(terms(text))


def fingerprint(obj):
    return digest(render(obj))
