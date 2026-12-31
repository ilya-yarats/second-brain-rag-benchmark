"""Build or byte-check the offline Russian reader for the two retrieval panels."""
import argparse
import base64
import hashlib
import json
from pathlib import Path

from nq_200 import load, require
from nq_final.explorer import article, verify

from . import OUT
from .protocol import ARMS, PANELS, TOP, catalog_entry

TEMPLATE = Path(__file__).with_suffix(".html")


def panel(decisions, passages):
    """Keep only displayed text, numeric Wikipedia revisions and the reference."""
    cases, chosen = [], set()
    counts = {arm: dict(hits=0, gain=0, loss=0, low=0) for arm in ARMS if arm != "baseline"}
    n = baseline = 0
    for qid, row in sorted(decisions.items()):
        arms, target, rank = row["arms"], row["target"], row["expanded_rank"]
        require(set(arms) == set(ARMS) and all(len(ids) == len(set(ids)) == TOP
                                               for ids in arms.values()), "Invalid top five")
        require(row["group"] == ("null" if target is None else "answer") and
                (target is None) == (row["stage"] == "null"), "Invalid target")
        for ids in arms.values():
            chosen.update(ids)
        event = {}
        if target is not None:
            chosen.add(target)
            before = target in arms["baseline"]
            require(before == (row["stage"] == "hit"), "Invalid baseline hit")
            n += 1
            baseline += before
            for arm, tally in counts.items():
                hit = target in arms[arm]
                status = ("kept" if hit else "loss") if before else ("gain" if hit else "miss")
                if arm == "page" and status == "miss" and rank is not None:
                    status = "low"
                event[arm] = status
                tally["hits"] += hit
                if status in tally:
                    tally[status] += 1
        page = arms["page"]
        expected = page.index(target) + 1 if target in page else None
        require((rank is None or (target is not None and type(rank) is int and rank > 0))
                and expected == (rank if rank and rank <= TOP else None), "Wrong page rank")
        cases.append(dict(id=qid, event=event, **{k: row[k] for k in
                          ("question", "stage", "arms", "target", "extra", "expanded_rank")}))
    docs = {}
    for pid in sorted(chosen):
        doc = passages[pid]
        oldid, candidate, _ = catalog_entry(pid, doc)
        source = article(doc["locators"][0])
        require(oldid > 0 and type(candidate) is int, "Invalid displayed location")
        docs[pid] = dict(source, candidate=candidate, body=doc["body"])
    return dict(n=n, baseline=baseline, counts=counts, cases=cases, docs=docs)


def render(data):
    template = TEMPLATE.read_text(encoding="utf8")
    script = template.split("<script>")[1].split("</script>")[0].encode()
    signature = base64.b64encode(hashlib.sha256(script).digest()).decode()
    raw = json.dumps(data, ensure_ascii=False, sort_keys=True, separators=(",", ":"), allow_nan=False)
    # Script data is raw text. Never let even an inert JSON string close the element.
    return template.replace("__SCRIPT_HASH__", signature).replace("__DATA__", raw.replace("<", r"\u003c"))


def report():
    return render({name: panel(load(OUT / f"{name}-decisions.json"),
                               load(OUT / f"{name}-passages.json")) for name in PANELS})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--write", action="store_true", help="Create only if missing")
    path = OUT / "explorer.ru.html"
    args = parser.parse_args()
    verify(path, report(), args.write)
    print(f"{path.name}: both panels verified")
