"""Build or byte-check the offline reader for the fixed twenty candidates."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

from nq_200 import load, require
from nq_final.explorer import article, verify
from nq_inpage.protocol import catalog_entry

from . import ARMS, OUT, PANELS


def outcome(target, before, after):
    if target is None:
        return "null"
    if target not in before:
        return "outside"
    if target in before[:5]:
        return "kept" if target in after[:5] else "loss"
    return "gain" if target in after[:5] else "low"


def panel(decisions):
    """Store the twenty IDs once per query. Each ordering indexes the baseline."""
    cases = []
    counts = {arm: dict(hits=0, gain=0, loss=0, low=0) for arm in ARMS if arm != "baseline"}
    n = baseline = outside = 0
    for qid, row in sorted(decisions.items()):
        arms, target = row["arms"], row["target"]
        require(set(arms) == set(ARMS), "Invalid methods")
        ids = arms["baseline"]
        pos = {pid: i for i, pid in enumerate(ids)}
        require(len(pos) == 20 and all(len(order) == 20 and set(order) == pos.keys()
                                        for order in arms.values()), "Invalid permutation")
        events = {a: outcome(target, ids, arms[a]) for a in counts}
        n += target is not None
        baseline += target in ids[:5]
        outside += target is not None and target not in pos
        for arm, event in events.items():
            counts[arm]["hits"] += event in ("gain", "kept")
            if event in ("gain", "loss", "low"):
                counts[arm][event] += 1
        cases.append(dict(id=qid, question=row["question"], ids=ids, target=target, event=events,
                          arms={a: [pos[p] for p in order] for a, order in arms.items()}))
    return dict(cases=cases, n=n, baseline=baseline, outside=outside, counts=counts)


def sources(docs, panels):
    chosen = set()
    for data in panels:
        for row in data["cases"]:
            chosen.update(row["ids"])
            if row["target"] is not None:
                chosen.add(row["target"])
    require(chosen <= docs.keys(), "Missing source")
    result = {}
    for pid in sorted(chosen):
        doc = docs[pid]
        oldid, candidate, _ = catalog_entry(pid, doc)
        require(oldid > 0 and type(candidate) is int, "Invalid source")
        result[pid] = dict(article(doc["locators"][0]), candidate=candidate, body=doc["body"])
    return result


def render(data):
    template = Path(__file__).with_suffix(".html").read_text(encoding="utf8")
    script = template.split("<script>")[1].split("</script>")[0].encode()
    signature = base64.b64encode(hashlib.sha256(script).digest()).decode()
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    return template.replace("__SCRIPT_HASH__", signature).replace("__DATA__", raw.replace("<", r"\u003c"))


def report():
    data = {name: panel(load(OUT / f"{name}-decisions.json")) for name in PANELS}
    data["docs"] = sources(load(OUT / "passages.json"), data.values())
    return render(data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Create only if missing")
    path = OUT / "explorer.ru.html"
    args = parser.parse_args()
    verify(path, report(), args.write)
    print(f"{path.name}: all three panels verified")
