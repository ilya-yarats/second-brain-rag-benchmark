"""Recreate all tables locally from the frozen observations and evidence readings."""
import argparse
import re
from collections import Counter, defaultdict

from nq_200 import QUOTAS, fingerprint, freeze, load, norm, require
from nq_200 import format_check
from nq_200.score import f1, ledger, location, matrix, percentiles, ratio, snapshot as old_snapshot
from nq_200.run import parse as old_parser
from nq_pilot import digest
from . import OLD, OUT
from .audit import proposals
from .compare import compare
from .design import STAGES, reference_packet
from .paired import PRIMARY, compute
from .prompts import parse


def corpus_check():
    require(old_snapshot() == load("manifest.json"), "Historical archive changed")
    index = load(OUT / "index.json")
    for file in ("queries", "key", "passages", "ranking", "excluded"):
        field = "exclusions" if file == "excluded" else file
        require(fingerprint(load(OUT / f"{file}.json")) == index[field+"_sha256"], file)
    docs = load(OUT / "passages.json")
    ranks = load(OUT / "ranking.json")
    require(set().union(*ranks.values()) == docs.keys(), "Unmatched passage")
    for pid, doc in docs.items():
        require(pid == digest(doc["body"])[:20], "Invalid paragraph hash")
        for loc in doc["locators"]:
            start, end = loc["tokens"]
            require(0 <= start < end and loc["candidate"] >= 0 and
                    loc["url"].split("oldid=")[-1].isdigit(), "Invalid locator")


def votes(cards):
    old = reference_packet()
    require(all(cards[k] == v for k, v in old.items()), "Reference mismatch")
    a, b = [ledger(OUT / f"ref_{l}.tsv", old.keys()) |
            ledger(OUT / f"audit_{l}.tsv", cards.keys()-old.keys()) for l in "ab"]
    return {k: dict(a=a[k], b=b[k], consensus=a[k] if a[k] == b[k] else "U") for k in cards}


def evidence_rows(hits, decisions, readings):
    keys = {f: load(f / "key.json") for f in (OLD, OUT)}
    docs = {f: load(f / "passages.json") for f in (OLD, OUT)}
    for name, record in decisions.items():
        stage, kind, cell, k = name.split("/")
        folder = OLD if kind == "old" else OUT
        ref = keys[folder][k]
        rank, check = hits[folder].get(k, (None, None))
        if kind in ("remove", "empty"):
            rank, check = None, None
        code, pid = record["code"], record["pid"]
        delivered = record["status"] == "answer"
        candidate = record["candidate"]
        truth = ref["answer"]
        match = bool(truth and candidate and norm(candidate) == norm(truth))
        support = readings[code]["consensus"] if code else None
        require(bool(code) == bool((delivered or record["extra"]) and cell != "span"),
                "Audit coverage error")
        yield dict(**record, stage=stage, kind=kind, cell=cell, k=k, group=ref["group"],
                   rank=rank, confirmed=bool(check and readings[check]["consensus"] == "S"),
                   citation=bool(delivered and pid and location(docs[folder][pid], ref)),
                   exact=delivered and match,
                   f1=f1(candidate if delivered else "", truth) if truth else None,
                   label=support if delivered else None,
                   benefit=delivered and match and support == "S",
                   harm=delivered and support == "N",
                   extra_supported=bool(record["extra"] and support == "S"),
                   extra_exact=bool(record["extra"] and match and support == "S"))


def tally(rows):
    refs = [r for r in rows if r["group"] != "null"]
    answers = [r for r in rows if r["status"] == "answer"]
    counts = Counter(r["label"] for r in answers if r["label"])
    hits = [r for r in refs if r["rank"]]
    sure = [r for r in hits if r["confirmed"]]
    outcomes = Counter(r["status"] for r in rows)
    result = dict(n=len(rows), reference=len(refs), delivered=len(answers), outcomes=outcomes,
                invalid=outcomes["malformed"]+outcomes["broken"],
                truncated=sum(r["stop"] == "length" for r in rows),
                support={s: counts[s] for s in "SNU"}, precision=ratio(counts["S"], sum(counts.values())),
                risk_plus_unclear=counts["N"]+counts["U"],
                nonexact_given=sum(r["status"] == "answer" and not r["exact"] for r in refs),
                exact=sum(r["exact"] for r in refs), benefit=sum(r["benefit"] for r in refs),
                f1=ratio(sum(r["f1"] for r in refs), len(refs)),
                accepted=sum(r["citation"] for r in refs),
                joint=sum(r["benefit"] and r["citation"] for r in refs),
                outside_accepted=sum(r["label"] == "S" and not r["citation"] for r in refs),
                hits=len(hits), confirmed=len(sure),
                refused_hit=sum(r["status"] == "unknown" for r in hits),
                refused_confirmed=sum(r["status"] == "unknown" for r in sure),
                extras={e: dict(n=len(sub), supported=sum(r["extra_supported"] for r in sub),
                                supported_exact=sum(r["extra_exact"] for r in sub))
                        for e in ("prefix", "first_line", "numeric", "object", "fence")
                        if (sub := [r for r in rows if r["extra"] == e])})
    if rows and all(r.get("cell") == "span" for r in rows):
        for metric in ("support", "precision", "risk_plus_unclear", "benefit", "accepted",
                       "joint", "outside_accepted"):
            result[metric] = None
    return result


def performance(rows):
    seconds = sum(r["cost"] for r in rows) / 1000
    tokens = sum(r["tokens"] for r in rows)
    return dict(seconds=round(seconds, 3), calls_per_s=ratio(len(rows), seconds),
                tokens=tokens, output_tokens_per_s=ratio(tokens, seconds),
                latency_ms=percentiles([r["ms"] for r in rows]), peak=max(r["peak"] for r in rows))


def transition(before, after, a="benefit", b="benefit"):
    require(before.keys() == after.keys(), "Unpaired outcomes")
    return dict(gain=sum(not v[a] and after[k][b] for k, v in before.items()),
                loss=sum(v[a] and not after[k][b] for k, v in before.items()))


def archive(rows, hits, readings):
    previous = load("pairs.json")
    doc, ranks, keys = (load(f + ".json") for f in ("passages", "ranking", "key"))
    raw = load("generation.json")["results"]
    review = format_check.summarize()
    require(review == load("format/review.json"), "Prefix ledger mismatch")
    restored = {}
    for k, r in raw.items():
        require(old_parser(r["raw"])[0] == previous[k]["ordinary"], "Original parser drift")
        status, answer, i = parse(r["raw"], "text", range(1, 6), True)
        if status == "answer" and previous[k]["ordinary"] != "delivered":
            record = review["prefix"][k]
            require(record["answer"] == answer and record["pid"] == ranks[k][i-1], "Prefix mismatch")
            restored[k] = record
    require(restored.keys() == review["prefix"].keys(), "Prefix coverage")
    initial, conditions = {}, defaultdict(dict)
    for k, (i, code) in hits.items():
        p = previous[k]
        require(p["reference_rank"] == i, "Old hit drift")
        answer = keys[k]["answer"]
        body = doc[ranks[k][i-1]]["body"]
        s = p["evidence"]["audit"] if p["evidence"] else None
        initial[k] = dict(refused=p["ordinary"] == "abstained", exact=p["exact"],
                          label=s, benefit=p["exact"] and s == "S", harm=s == "N",
                          confirmed=readings[code]["consensus"],
                          literal=f" {norm(answer)} " in f" {norm(body)} ")
    for r in rows:
        conditions[r["cell"]][r["k"]] = r
    before = conditions["five"]
    result = {}
    for name, cond in conditions.items():
        metric = "exact" if name == "span" else "benefit"
        new = [r for k, r in cond.items() if initial[k]["refused"]]
        result[name] = dict(all=tally(list(cond.values())), refused=tally(new),
                            vs_archive=transition(initial, cond, metric, metric),
                            vs_five=transition(before, cond, metric, metric),
                            exact_vs_five=transition(before, cond, "exact", "exact"),
                            harm_vs_five=None if name == "span" else transition(before, cond, "harm", "harm"))
    return dict(original=Counter(v["ordinary"] for v in previous.values()),
                prefix=Counter(v["audit"] for v in restored.values()),
                prefix_benefit=sum(v["audit"] == "S" and bool(v["exact"]) for v in restored.values()),
                available=Counter(r["confirmed"] for r in initial.values()),
                refusals=Counter(r["confirmed"] for r in initial.values() if r["refused"]),
                literal_refusals=sum(r["refused"] and r["literal"] for r in initial.values()),
                interventions=result, last_vs_first=transition(conditions["first"], conditions["last"]))


def format_signals(rows):
    """Descriptive observations, never proposals or source-support credit."""
    q, ranks, docs = (load(OUT / f"{n}.json") for n in ("key", "ranking", "passages"))
    signals = defaultdict(Counter)
    for stage in STAGES:
        if stage == "diagnostic":
            continue
        raw = {uid: r["raw"].strip() for block in load(OUT / (stage+".json"))["blocks"]
               for uid, r in block["results"].items()}
        for row in rows:
            if stage != row["stage"] or row["kind"] != "main":
                continue
            text = raw[row["uid"]]
            k = row["k"]
            signal = signals[stage+"/"+row["cell"]]
            bare = re.fullmatch(r"\[([1-5])\]", text)
            if bare:
                signal["only_number"] += 1
                loc = docs[ranks[k][int(bare[1])-1]]
                if location(loc, q[k]):
                    signal["only_number_accepted"] += 1
            if row["status"] in ("broken", "malformed"):
                if "UNKNOWN" in text.upper():
                    signal["invalid_with_unknown"] += 1
                if text == "null\nnull":
                    signal["two_bare_nulls"] += 1
            if text.startswith("```") and text.endswith("```"):
                signal["markdown"] += 1
            if row["extra"] == "first_line" and (
                    "UNKNOWN" in text.upper() or text.count("[") > 1):
                signal["mixed_first_line"] += 1
    return dict(signals)


def summarize(rows, hits, readings):
    arms, old, main = defaultdict(lambda: defaultdict(list)), [], []
    for row in rows:
        if row["kind"] == "old":
            old.append(row)
            continue
        arm = row["stage"] + "/" + row["cell"]
        arms[arm][row["kind"]].append(row)
        if row["kind"] == "main":
            main.append(row)
    require(len(main) == 2800 and len(old) == 520 and len(rows) == 4160, "Missing decisions")
    by_arm = {}
    for arm, kinds in arms.items():
        panel = kinds["main"]
        require(Counter(r["group"] for r in panel) == QUOTAS and
                all(len(kinds[k]) == 20 for k in ("empty", "intact", "remove")), "Missing arm")
        matched = [{r["k"]: r for r in kinds[t]} for t in ("intact", "remove")]
        by_arm[arm] = dict(
            total=tally(panel), performance=performance(panel),
            strata={g: tally([r for r in panel if r["group"] == g]) for g in QUOTAS},
            controls={kind: tally(kinds[kind]) for kind in ("empty", "intact", "remove")},
            empty_flags=[r["k"] for r in kinds["empty"] if r["status"] != "unknown"],
            removal={m: transition(*matched, m, m) for m in ("benefit", "harm")},
            readings={l: dict(benefit=sum(r["exact"] and readings[r["code"]][l] == "S"
                                          for r in panel if r["status"] == "answer"),
                              harm=sum(readings[r["code"]][l] == "N"
                                       for r in panel if r["status"] == "answer")) for l in "ab"})
    paired = compute(main)
    gates = {k: dict(advance=v["benefit"]["ci"][0] > 0 and v["harm"]["count"] <= 2,
                     zero=v["benefit"]["ci"][0] > 0 and v["harm"]["count"] <= 0)
             for k, v in paired["primary"].items()}
    sensitivity = {}
    for name, pairs in PRIMARY.items():
        def margin(fn):
            return sum(fn(by_arm[a]) - fn(by_arm[b]) for a, b in pairs)/len(pairs)

        sensitivity[name] = dict(
            by_reader={l: {m: margin(lambda d: d["readings"][l][m]) for m in ("benefit", "harm")}
                       for l in "ab"},
            harm_including_unclear=margin(lambda d: d["total"]["risk_plus_unclear"]))
    return dict(arms=by_arm, intervals=paired, gates=gates, sensitivity=sensitivity,
                format_signals=format_signals(main),
                old=archive(old, hits[OLD], readings),
                retrieval=dict(top1=sum(i == 1 for i, _ in hits[OUT].values()), top5=len(hits[OUT]),
                               availability=Counter(readings[c]["consensus"] for i, c in hits[OUT].values())),
                device=compare(load(OUT / "mac13.json"), load(OUT / "mac16.json")),
                agreement=dict(n=len(readings), matrix=matrix(readings.values(), "a", "b"),
                               matched=sum(v["a"] == v["b"] for v in readings.values())))


def snapshot():
    files = ["index", "queries", "key", "ranking", "passages", "excluded", "design",
             "mac13", "mac16", *STAGES]
    paths = [f + ".json" for f in files] + [f"{x}_{l}.tsv" for x in ("ref", "audit") for l in "ab"]
    return {f: digest((OUT / f).read_text()) for f in paths}


def replay(write=False):
    corpus_check()
    freeze(OUT / "manifest.json", snapshot(), write)
    cards, hits, decisions = proposals()
    readings = votes(cards)
    rows = list(evidence_rows(hits, decisions, readings))
    result = summarize(rows, hits, readings)
    freeze(OUT / "decisions.json", decisions, write)
    freeze(OUT / "metrics.json", result, write)
    print("Offline replay", fingerprint(result), len(rows), "decisions")
    return rows, result


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    replay(ap.parse_args().write)
