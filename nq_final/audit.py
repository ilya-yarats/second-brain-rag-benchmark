"""Deduplicate public evidence cards across retrieval arms, hide all conditions."""
import argparse
from nq_200 import fingerprint, freeze, load, require
from nq_200.score import ledger
from nq_quote.audit import combine_cards
from . import CACHE, OUT, SEARCH
from .run import proposals


def cards_for(parsed, questions, docs):
    cards, links = {}, {}
    for name, row in parsed.items():
        if row["state"] != "answer":
            continue
        k, doc = name.split("/")[-1], docs[row["pid"]]
        card = dict(question=questions[k], answer=row["answer"],
                    article=doc["title"], evidence=doc["body"])
        uid = fingerprint(card)[:16]
        require(cards.setdefault(uid, card) == card, "Evidence collision")
        links[name] = uid
    return cards, links


def inventory(partial=False):
    early = partial and not (SEARCH / "final-evidence.json").exists()
    parsed, _ = proposals(partial, early)
    docs = load(CACHE / "first-passages.json" if early else SEARCH / "final-evidence.json")
    return cards_for(parsed, load(OUT / "queries.json"), docs)[0]


def packets(size):
    cards = inventory(True)
    assigned = set()
    for path in sorted(CACHE.glob("blind-*.json")):
        for k, card in load(path).items():
            require(k not in assigned and cards[k] == card, "Changed packet")
            assigned.add(k)
    ids = sorted(cards.keys()-assigned)
    print(len(cards), "distinct,", len(assigned), "assigned,", len(ids), "pending")
    if size > 0 and ids:
        taken = ids[:size]
        path = CACHE / f"blind-{len(assigned):04}.json"
        freeze(path, {k: cards[k] for k in taken}, True)
        print(path.name, len(taken))


def readings(cards):
    a, b = (ledger(OUT / f"audit_{letter}.tsv", cards.keys()) for letter in "ab")
    return {k: dict(a=a[k], b=b[k], label=a[k] if a[k] == b[k] else "U") for k in cards}


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--batch", type=int, default=0)
    p.add_argument("--merge", action="store_true")
    args = p.parse_args()
    if args.merge:
        combine_cards(inventory(), CACHE, OUT)
    else:
        packets(args.batch)
