"""Public input panels, quote requests, strict decoding and cross-reader jobs."""
import argparse
import json
import re

from nq_200 import fingerprint, freeze, load, require
from nq_generation import OLD
from nq_generation.design import inputs, controls, main_panels
from nq_generation.prompts import prompt, parse, unique
from nq_pilot.verify import messages

from . import CACHE, OUT

POLICY = {"3b": "explicit", "7b": "original"}
MODELS = {"gen3": "reader3", "gen7": "g3-7b", "verify3": "g3-7b", "verify7": "reader3"}
LIMITS = {"gen3": 128, "gen7": 128, "verify3": 5, "verify7": 5}
BATCH = 6
QUOTE = (' Include a third field "quote" containing a short, continuous passage excerpt '
         'that directly establishes the answer. Copy it verbatim from the cited body, '
         'preserving spaces, capitalization and punctuation. Use no ellipses or edits.')


def request(q, docs, numbered, model, treatment, neutral=False):
    msg = prompt(q, docs, numbered, "json", POLICY[model], neutral)
    if treatment == "ask":
        s = msg[0]["content"].replace("exactly two fields", "exactly three fields")
        s = s.replace("as an integer.", "as an integer." + QUOTE)
        msg[0]["content"] = s.replace("both fields as null", "all three fields as null")
        require(QUOTE in msg[0]["content"] and "all three fields" in msg[0]["content"],
                "Baseline instruction changed")
    else:
        require(treatment == "base", "Unknown generation request")
    return msg


def proposal(raw, treatment, visible):
    """Never change quote characters or repair a malformed object."""
    if treatment == "base":
        status, answer, number = parse(raw, "json", visible)
        return status, answer, number, None
    require(treatment == "ask", "Unknown treatment")
    bad = ("malformed", None, None, None)
    try:
        obj = json.loads(raw, object_pairs_hook=unique)
    except ValueError:
        return bad
    if type(obj) is not dict or set(obj) != {"answer", "source", "quote"}:
        return bad
    if all(v is None for v in obj.values()):
        return "unknown", None, None, None
    quote = obj.pop("quote")
    if (not isinstance(quote, str) or not quote.strip() or
            re.search(r"[\ud800-\udfff]", quote)):
        return bad
    status, answer, number = parse(json.dumps(obj), "json", visible)
    if status == "unknown":
        return bad
    return status, answer, number, (quote if status == "answer" else None)


def match(quote, body):
    if quote is None:
        return None
    pos = body.find(quote)
    if pos >= 0:
        return [pos, pos+len(quote)]
    return None


def insert(packet, msg):
    uid = fingerprint(msg)[:20]
    require(packet.setdefault(uid, msg) == msg, "Prompt collision")
    return uid


def generation(model):
    q, ranks, docs = inputs(OUT)
    pairs = list(main_panels(q, ranks))
    pairs.extend(controls(q, ranks, docs, load(OUT / "key.json")))
    packet, index = {}, {}
    for k, kind, panel in pairs:
        for treatment in ("base", "ask"):
            msg = request(q[k], docs, panel, model, treatment, kind != "main")
            uid = insert(packet, msg)
            index[f"{kind}/{treatment}/{k}"] = dict(uid=uid, visible=panel)
    require(len(packet) == len(index) == 520, "Missing or duplicate generation request")
    return packet, index


def development(stage):
    q, ranks, docs = inputs(OLD)
    model = stage[-1] + "b"
    keys = sorted(q)[::16][:2]
    if stage.startswith("gen"):
        return [request(q[k], docs, list(enumerate(ranks[k], 1)), model, t)
                for k, t in zip(keys, ("base", "ask"))]
    return [messages(dict(question=q[k], answer="UNKNOWN", title=""), "") for k in keys]


def preparation(stage, packet, index, write):
    lock = dict(model=MODELS[stage], limit=LIMITS[stage], batch=BATCH, inputs=fingerprint(packet),
                mapping=fingerprint(index), calls=len(packet), assignments=len(index))
    freeze(OUT / f"{stage}-lock.json", lock, write)
    freeze(CACHE / f"{stage}.json", dict(lock=lock, warm=development(stage), jobs=packet), write)
    print(stage, lock["calls"], "requests", lock["inputs"])


def verification(model, index, output):
    """One verifier per generator, with only the proposed answer and evidence."""
    questions, _, docs = inputs(OUT)
    packet, links, parsed = {}, {}, {}
    for key, rec in sorted(index.items()):
        if rec["uid"] not in output:
            continue
        kind, treatment, k = key.split("/")
        visible = dict(rec["visible"])
        result = output[rec["uid"]]
        status, answer, number, quote = proposal(result["raw"], treatment, visible)
        pid = visible.get(number)
        row = dict(uid=rec["uid"], status=status, answer=answer, source=number,
                   pid=pid, quote=quote, offsets=None, whitespace_only=False, judge=None)
        parsed[key] = row
        if not pid:
            continue
        doc = docs[pid]
        body = doc["body"]
        if quote is not None:
            row["offsets"] = match(quote, body)
            if row["offsets"] is None:
                row["whitespace_only"] = " ".join(quote.split()) in " ".join(body.split())
                continue
        card = dict(question=questions[k], answer=answer, title=doc["title"])
        links[key] = row["judge"] = insert(packet, messages(card, quote if quote is not None else body))
    return packet, links, parsed


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("stage", choices=MODELS)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    model = args.stage[-1] + "b"
    packet, index = generation(model)
    if args.stage.startswith("verify"):
        from .replay import verify_stage
        outputs = verify_stage("gen"+model[0], packet, index)
        packet, index, parsed = verification(model, index, outputs)
        freeze(OUT / f"parsed-{model}.json", parsed, args.write)
    preparation(args.stage, packet, index, args.write)
