"""Reconstruct proposals before auditing them. No inference or external calls."""
import argparse
import csv
import json
import re
from collections import Counter

from nq_200 import load, freeze, fingerprint, require, QUOTAS
from nq_200.score import ledger, location
from . import OLD, OUT, CACHE
from .design import STAGES, inputs, requests, reference_packet
from .prompts import parse, unique
from .infer import BATCH, LIMIT
from . import assets
import models


def observations(stage, packets, mapping, partial=False):
    lock = load(OUT / "design.json")[stage]
    family = STAGES[stage]
    require(lock == dict(model=family, inputs=fingerprint(packets), mapping=fingerprint(mapping),
                         decisions=len(mapping), unique=len(packets)), "Request drift")
    path = OUT / f"{stage}.json"
    if path.exists():
        data = load(path)
        header, blocks = data["config"], data["blocks"]
        partial = False
    elif partial:
        log = CACHE / "checkpoints" / f"{stage}.jsonl"
        if not log.exists():
            return {}
        lines = log.read_bytes().split(b"\n")[:-1]
        if not lines:
            return {}
        header, blocks = json.loads(lines[0]), list(map(json.loads, lines[1:]))
    else:
        raise FileNotFoundError(path)
    revision = (models.REVISIONS | assets.REVISIONS)[family]
    require(header["inputs"] == lock["inputs"] and header["stage"] == stage and
            header["model"] == list(revision) and header["batch"] == BATCH and
            header["limit"] == LIMIT and header["seed"] == 0 and
            header["decoding"] == "greedy", "Wrong inference configuration")
    outputs = {}
    for block in blocks:
        size = len(block["results"])
        require(1 <= size <= BATCH and block["peak_bytes"] > 0 and
                block["elapsed_ms"] > 0, "Invalid batch")
        for uid, row in block["results"].items():
            require(uid in packets and uid not in outputs, "Unexpected or duplicate request")
            require(0 < row["prompt_n"] <= 4096 and 0 <= row["ms"] <= block["elapsed_ms"]
                    and len(row["ids"]) <= LIMIT and isinstance(row["raw"], str)
                    and all(type(t) is int and t >= 0 for t in row["ids"])
                    and (row["stop"] == "stop" or
                         (row["stop"] == "length" and len(row["ids"]) == LIMIT)),
                    "Invalid output record")
            outputs[uid] = dict(**row, cost=block["elapsed_ms"]/size, peak=block["peak_bytes"])
    if not partial:
        require(outputs.keys() == packets.keys(), "Missing request")
        order = sorted(outputs, key=lambda u: (packets[u]["grammar"], outputs[u]["prompt_n"], u))
        require(header["rendered"] == fingerprint([(u, outputs[u]["rendered"]) for u in order]),
                "Changed rendered inputs")
        expected = []
        for flag in (False, True):
            subset = [u for u in order if packets[u]["grammar"] == flag]
            expected.extend(set(subset[i:i+BATCH]) for i in range(0, len(subset), BATCH))
        require(expected == [set(b["results"]) for b in blocks], "Changed batch boundaries")
    return outputs


def inspection(raw, form, valid):
    """Return one optional audit-only candidate from a failed strict parse."""
    if form == "text":
        for name, fragment in (("prefix", raw), ("first_line", raw.strip().partition("\n")[0])):
            status, a, i = parse(fragment, form, valid, True)
            if status == "answer":
                return name, a, i
    if form == "json":
        # Exploratory only. Strip one complete Markdown fence, change nothing inside.
        fenced = re.fullmatch(r"```(?:json)?[ \t]*\r?\n(.*?)\r?\n```", raw.strip(), re.S)
        if fenced:
            status, a, i = parse(fenced[1], form, valid)
            if status == "answer":
                return "fence", a, i
        try:
            obj, _ = json.JSONDecoder(object_pairs_hook=unique).raw_decode(raw.strip())
            if isinstance(obj, dict) and type(obj.get("answer")) is int:
                obj["answer"] = str(obj["answer"])
                name = "numeric"
            else:
                name = "object"
            status, a, i = parse(json.dumps(obj), form, valid)
            if status == "answer":
                return name, a, i
        except ValueError:
            pass
    return None, None, None


def add_card(cards, question, answer, doc):
    card = dict(question=question, answer=answer, article=doc["title"], paragraph=doc["body"])
    code = fingerprint(card)[:12]
    require(cards.setdefault(code, card) == card, "Audit collision")
    return code


def references(folder, cards):
    q, ranks, docs = inputs(folder)
    keys = load(folder / "key.json")
    require(q.keys() == keys.keys() == ranks.keys() and
            Counter(v["group"] for v in keys.values()) == QUOTAS, "Stratum mismatch")
    hits = {}
    for k, ref in keys.items():
        require(len(set(ranks[k])) == len(ranks[k]) == 5, "Invalid ranking")
        for i, pid in enumerate(ranks[k], 1):
            if location(docs[pid], ref):
                hits[k] = (i, add_card(cards, q[k], ref["answer"], docs[pid]))
                break
    return hits


def proposals(partial=False):
    cards, decisions = {}, {}
    hits = {folder: references(folder, cards) for folder in (OLD, OUT)}
    for stage in STAGES:
        packets, mapping = requests(stage)
        outputs = observations(stage, packets, mapping, partial)
        folder = OLD if stage == "diagnostic" else OUT
        q, _, docs = inputs(folder)
        for name, panel in sorted(mapping.items()):
            uid = panel["uid"]
            if uid not in outputs:
                continue
            kind, cell, k = name.split("/")
            form = ("json" if cell.startswith(("json", "schema")) else
                    "span" if cell == "span" else "text")
            visible = dict(panel["displayed"])
            r = outputs[uid]
            status, answer, number = parse(r["raw"], form, visible)
            extra = None
            if status == "malformed":
                extra, answer, number = inspection(r["raw"], form, visible)
            pid = visible.get(number)
            code = add_card(cards, q[k], answer, docs[pid]) if pid else None
            # Auxiliary fields are disjoint from the strict decision.
            decisions[f"{stage}/{name}"] = dict(uid=uid, status=status, extra=extra,
                candidate=answer, pid=pid, code=code, stop=r["stop"], tokens=len(r["ids"]),
                ms=r["ms"], cost=round(r["cost"], 6), peak=r["peak"])
    return cards, hits, decisions


def packet(size):
    cards, _, rows = proposals(True)
    done = reference_packet()
    for path in sorted(CACHE.glob("blind-*.json")):
        for k, v in load(path).items():
            require(k not in done and cards[k] == v, "Audit packet drift")
            done[k] = v
    fresh = sorted(cards.keys() - done.keys())
    print(len(rows), "decisions,", len(cards), "unique readings,", len(fresh), "pending")
    if size and fresh:
        path = CACHE / f"blind-{len(done):04}.json"
        freeze(path, {k: cards[k] for k in fresh[:size]}, True)
        print(path, min(size, len(fresh)))


def merge():
    cards, _, _ = proposals()
    for letter in "ab":
        combined = {}
        for path in sorted(CACHE.glob("blind-*.json")):
            keys = load(path)
            require(all(v == cards[k] for k, v in keys.items()), "Wrong card")
            tsv = path.with_name(path.stem + f"_{letter}.tsv")
            ledger(tsv, keys.keys())
            with tsv.open() as f:
                for row in csv.DictReader(f, delimiter="\t"):
                    require(row["id"] not in combined, "Duplicate reading")
                    combined[row["id"]] = row
        require(combined.keys() == cards.keys() - reference_packet().keys(), "Incomplete readings")
        with (OUT / f"audit_{letter}.tsv").open("x") as f:
            writer = csv.DictWriter(f, ("id", "label", "reason"), delimiter="\t", lineterminator="\n")
            writer.writeheader()
            writer.writerows(combined[k] for k in sorted(combined))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--packet", type=int, default=0)
    ap.add_argument("--merge", action="store_true")
    args = ap.parse_args()
    if args.merge:
        merge()
    else:
        packet(args.packet)
