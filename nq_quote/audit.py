"""Deduplicate evidence without showing conditions, verification, rank or gold."""
import argparse
import csv
from collections import Counter

from nq_200 import freeze, fingerprint, load, require
from nq_200.score import ledger
from nq_generation.design import inputs
from . import CACHE, OUT
from .protocol import POLICY
from .replay import observations


def cards_for(parsed, q, docs):
    """Return content-addressed cards and separate private mappings."""
    cards, links = {}, {}
    for key, row in parsed.items():
        if row["status"] != "answer":
            continue
        k = key.split("/")[-1]
        doc = docs[row["pid"]]
        views = {"paragraph": doc["body"]}
        if row["offsets"] is not None:
            i, j = row["offsets"]
            require(0 <= i < j <= len(doc["body"]) and doc["body"][i:j] == row["quote"],
                    "Quote locator mismatch")
            views["excerpt"] = row["quote"]
        links[key] = {}
        for scope, evidence in views.items():
            card = dict(question=q[k], article=doc["title"], answer=row["answer"], evidence=evidence)
            code = fingerprint(card)[:16]
            require(cards.setdefault(code, card) == card, "Audit collision")
            links[key][scope] = code
    return cards, links


def inventory(partial=False):
    q, _, docs = inputs(OUT)
    cards, links = {}, {}
    for model in POLICY:
        _, parsed, _ = observations(model, partial, False)
        data, links[model] = cards_for(parsed, q, docs)
        for code, card in data.items():
            require(cards.setdefault(code, card) == card, "Card drift")
    return cards, links


def packets(size, view):
    cards, links = inventory(True)
    done = {}
    for path in sorted(CACHE.glob("blind-*.json")):
        for key, card in load(path).items():
            require(key not in done and cards[key] == card, "Packet drift")
            done[key] = card
    pending = {}
    for scope in ("paragraph", "excerpt"):
        pool = {pair[scope] for index in links.values() for pair in index.values() if scope in pair}
        pending[scope] = sorted(pool-done.keys())
    print(len(cards), "unique cards,", len(done), "assigned, remaining by view",
          {k: len(v) for k, v in pending.items()})
    if size and pending[view]:
        path = CACHE / f"blind-{len(done):04}.json"
        subset = {k: cards[k] for k in pending[view][:size]}
        freeze(path, subset, True)
        print(path.name, len(subset))


def combine():
    cards, _ = inventory()
    combine_cards(cards, CACHE, OUT)


def combine_cards(cards, cache, out):
    """Check and join two independent ledgers for content-addressed cards."""
    ledgers = {}
    for letter in "ab":
        data = {}
        for path in sorted(cache.glob("blind-*.json")):
            batch = load(path)
            require(all(cards[k] == v and k not in data for k, v in batch.items()),
                    "Changed or repeated card")
            tsv = path.with_name(path.stem+f"_{letter}.tsv")
            ledger(tsv, batch.keys())
            with tsv.open() as stream:
                for row in csv.DictReader(stream, delimiter="\t"):
                    data[row["id"]] = row
        require(cards.keys() == data.keys(), "Incomplete audit")
        ledgers[letter] = data
    require(all(not (out / f"audit_{letter}.tsv").exists() for letter in ledgers),
            "Preserve the existing audit")
    for letter, data in ledgers.items():
        with (out / f"audit_{letter}.tsv").open("x") as stream:
            writer = csv.DictWriter(stream, ("id", "label", "reason"), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(data[k] for k in sorted(data))
        print("Merged", letter, Counter(row["label"] for row in data.values()))


def readings(cards):
    a, b = (ledger(OUT / f"audit_{letter}.tsv", cards.keys()) for letter in "ab")
    return {k: dict(a=a[k], b=b[k], label=a[k] if a[k] == b[k] else "U") for k in cards}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--batch", type=int, default=0)
    ap.add_argument("--view", choices=("paragraph", "excerpt"), default="paragraph")
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()
    if args.merge:
        combine()
    else:
        packets(args.batch, args.view)
