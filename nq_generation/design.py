"""Build blind inference requests and a separate local map to displayed sources."""
import argparse
from nq_200 import load, require, freeze, fingerprint
from nq_200.score import location
from . import OUT, CACHE, OLD
from .prompts import prompt

CORE = ("reader", "reader3")
OTHERS = ("g3-smol", "g3-7b")
CORE_CELLS = ("text-original", "json-original", "text-explicit", "json-explicit")
ALL_CELLS = CORE_CELLS + ("schema-original",)
STAGES = {"diagnostic": "reader", **{k: k for k in CORE+OTHERS}}


def cells(family):
    return ALL_CELLS if family in CORE else ALL_CELLS[:2]


def inputs(directory):
    return [load(directory / f"{n}.json") for n in ("queries", "ranking", "passages")]


def development_inputs():
    q, ranks, docs = inputs(OLD)
    return [prompt(q[k], docs, list(enumerate(ranks[k], 1)), "json" if i%2 else "text")
            for i, k in enumerate(sorted(q)[::16][:12])]


def reference_packet():
    q, ranks, docs = inputs(OLD)
    refs = load(OLD / "key.json")
    packet = {}
    for k, row in load(OLD / "pairs.json").items():
        if row["reference_rank"]:
            p = docs[ranks[k][row["reference_rank"]-1]]
            card = dict(question=q[k], answer=refs[k]["answer"],
                        article=p["title"], paragraph=p["body"])
            packet[fingerprint(card)[:12]] = card
    require(len(packet) == 104, "Reference count changed")
    return packet


def archive():
    q, ranks, docs = inputs(OLD)
    for k, row in sorted(load(OLD / "pairs.json").items()):
        if not row["reference_rank"]:
            continue
        full = list(enumerate(ranks[k], 1))
        selected = full[row["reference_rank"]-1]
        rest = [x for x in full if x != selected]
        for name, numbered in (("five", full), ("alone", [selected]),
                               ("first", [selected]+rest), ("last", rest+[selected]),
                               ("span", full)):
            yield k, name, "span" if name == "span" else "text", numbered


def main_panels(q, ranks):
    for k in sorted(q):
        yield k, "main", list(enumerate(ranks[k], 1))


def controls(q, ranks, docs, refs):
    empty = removal = 0
    for k in sorted(q):
        if refs[k]["group"] == "null":
            continue
        if empty < 20:
            yield k, "empty", []
            empty += 1
        full = list(enumerate(ranks[k], 1))
        kept = [(i, pid) for i, pid in full if not location(docs[pid], refs[k])]
        if len(kept) < 5 and removal < 20:
            yield k, "intact", full
            yield k, "remove", kept
            removal += 1
    require(removal == empty == 20, "Insufficient control cases")


def requests(stage):
    historical = stage == "diagnostic"
    q, ranks, docs = inputs(OLD if historical else OUT)
    packets, mapping = {}, {}
    def add(k, kind, cell, displayed, messages, grammar):
        payload = dict(messages=messages, grammar=grammar)
        uid = fingerprint(payload)[:20]
        require(uid not in packets or payload == packets[uid], "Packet collision")
        packets[uid] = payload
        mapping[f"{kind}/{cell}/{k}"] = dict(uid=uid, displayed=displayed)

    if historical:
        for k, name, form, pairs in archive():
            add(k, "old", name, pairs, prompt(q[k], docs, pairs, form, neutral=True), False)
    else:
        panels = list(main_panels(q, ranks))
        panels.extend(controls(q, ranks, docs, load(OUT / "key.json")))
        for k, kind, pairs in panels:
            for cell in cells(stage):
                fmt, policy = cell.split("-")
                msg = prompt(q[k], docs, pairs, "json" if fmt == "schema" else fmt,
                             policy, neutral=kind != "main")
                add(k, kind, cell, pairs, msg, fmt == "schema")
    return packets, mapping


def design(write):
    dev = CACHE / "device-input.json"
    if write and not dev.exists():
        freeze(dev, development_inputs(), True)
    require(load(dev) == development_inputs(), "Device prompts changed")
    freeze(CACHE / "reference-blind.json", reference_packet(), write)
    hashes = {}
    for stage, family in STAGES.items():
        packets, mapping = requests(stage)
        freeze(CACHE / f"{stage}.json", packets, write)
        hashes[stage] = dict(model=family, decisions=len(mapping), unique=len(packets),
                             inputs=fingerprint(packets), mapping=fingerprint(mapping))
        print(stage, hashes[stage]["unique"], "requests for", len(mapping), "decisions")
    freeze(OUT / "design.json", hashes, write)
    freeze(CACHE / "design.json", hashes, write)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    design(ap.parse_args().write)
