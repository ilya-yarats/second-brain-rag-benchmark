"""Pair new blind readings with exact matches from the preceding study."""
import argparse

from nq_200 import fingerprint, freeze, load, require
from nq_200.score import ledger
from nq_quote.audit import combine_cards, inventory as previous, readings
from . import CACHE, OUT
from .design import assessment, outputs, selection, source
from .paired import MODELS


def panel(model):
    src = source(model)
    cases, questions, docs, _ = src
    packet, links = selection(src)
    selected = outputs("select"+model[0], packet, links)
    jobs, index = assessment(src, links, selected)
    cards = {}
    for name, loc in links.items():
        obj = cases[name]
        doc = docs[loc["pid"]]
        loc["cards"] = {}
        for arm, view in index[name]["views"].items():
            i, j = view["offsets"]
            body = doc["body"]
            require(0 <= i < j <= len(body), "Evidence outside source")
            card = dict(question=questions[name.split("/")[1]], article=doc["title"],
                        answer=obj["answer"], evidence=body[i:j])
            code = fingerprint(card)[:16]
            require(cards.setdefault(code, card) == card, "Card collision")
            loc["cards"][arm] = code
    return src, links, selected, jobs, index, cards


def inventory(partial=False):
    old, _ = previous()
    fresh, panels, used = {}, {}, set()
    for m in MODELS:
        if partial and not (OUT / f"select{m[0]}.json").exists():
            continue
        panels[m] = panel(m)
        for k, card in panels[m][-1].items():
            if k in old:
                require(old[k] == card, "Previous card changed")
                used.add(k)
            else:
                require(fresh.setdefault(k, card) == card, "Collision across readers")
    return panels, fresh, used, old


def readings_for(fresh, used, old):
    inherited = readings(old)
    a, b = (ledger(OUT / f"audit_{letter}.tsv", fresh.keys()) for letter in "ab")
    votes = {k: dict(a=a[k], b=b[k], label=a[k] if a[k] == b[k] else "U") for k in fresh}
    votes.update({k: inherited[k] for k in used})
    return votes


def packets(n, view):
    panels, fresh, used, _ = inventory(True)
    assigned = set()
    for path in CACHE.glob("blind-*.json"):
        for k, card in load(path).items():
            require(k not in assigned and fresh[k] == card, "Drift in assigned cards")
            assigned.add(k)
    pending = {}
    for arm in ("sentence", "neighbors"):
        ids = {v["cards"][arm] for panel_data in panels.values()
               for v in panel_data[1].values() if arm in v["cards"]}
        pending[arm] = sorted(ids - used - assigned)
    print(len(used), "reused,", len(fresh), "new,", len(assigned), "assigned, pending",
          {a: len(ids) for a, ids in pending.items()})
    if n and pending[view]:
        require(n > 0, "Positive batch size required")
        path = CACHE / f"blind-{len(assigned):04}.json"
        subset = {k: fresh[k] for k in pending[view][:n]}
        freeze(path, subset, True)
        print(path.name, len(subset))


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--view", choices=("sentence", "neighbors"), default="sentence")
    p.add_argument("--batch", type=int, default=0)
    p.add_argument("--merge", action="store_true")
    args = p.parse_args()
    if args.merge:
        _, fresh, _, _ = inventory()
        combine_cards(fresh, CACHE, OUT)
    else:
        packets(args.batch, args.view)
