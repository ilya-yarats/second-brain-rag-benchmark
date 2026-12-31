"""End-to-end replay with independent passage and quote labels."""
import argparse
import re
from collections import Counter, defaultdict
from statistics import median

from nq_200 import QUOTAS, fingerprint, freeze, load, norm, require
from nq_200.score import grade, location, percentiles, ratio
from nq_generation.design import inputs
from nq_pilot import contains, digest

from . import OUT
from .audit import cards_for, readings
from .paired import ARMS, compute
from .protocol import MODELS, POLICY
from .replay import observations

PANELS = {"main": 200, "intact": 20, "remove": 20, "empty": 20}
LABELS = ("S", "N", "U")


def source_check():
    meta = load(OUT / "index.json")
    for name in ("key", "queries", "ranking", "passages", "excluded"):
        field = "exclusions" if name == "excluded" else name
        require(fingerprint(load(OUT / f"{name}.json")) == meta[field+"_sha256"],
                f"Changed frozen {name}")
    q, ranks, docs = inputs(OUT)
    keys = load(OUT / "key.json")
    require(q.keys() == ranks.keys() == keys.keys() and
            Counter(r["group"] for r in keys.values()) == QUOTAS, "Cohort drift")
    require(all(len(v) == len(set(v)) == 5 for v in ranks.values()) and
            set().union(*ranks.values()) == docs.keys(), "Ranking drift")
    for pid, doc in docs.items():
        require(digest(doc["body"])[:20] == pid and doc["locators"], "Passage drift")
        for loc in doc["locators"]:
            start, end = loc["tokens"]
            require(0 <= start < end and loc["candidate"] >= 0 and
                    loc["url"].split("oldid=")[-1].isdigit(), "Invalid source position")
    positions = {}
    for k, ids in ranks.items():
        positions[k] = next((i for i, pid in enumerate(ids, 1) if location(docs[pid], keys[k])), None)
    return dict(top1=sum(i == 1 for i in positions.values()),
                top5=sum(bool(i) for i in positions.values()),
                by_group=Counter(keys[k]["group"] for k, i in positions.items() if i),
                positions=positions,
                echoes=[k for k in sorted(q) if any(contains(docs[p]["body"], q[k]) for p in ranks[k])])


def disposition(status, arm, offsets, verdict):
    if status != "answer":
        return status
    if arm in {"literal", "verified"} and offsets is None:
        return "not_verbatim"
    if arm in {"verified", "check"} and verdict != "S":
        return {"U": "ambiguous", "N": "unsupported", "invalid": "invalid_verdict"}[verdict]
    return "delivered"


def evaluate(model, record, links, checked, generated, votes, docs, keys):
    rows = []
    for name, obj in sorted(record.items()):
        kind, condition, k = name.split("/")
        card_ids = links.get(name, {})
        verdict = grade(checked[obj["judge"]]["raw"]) if obj["judge"] else None
        answer, pid, exact_span = obj["answer"], obj["pid"], obj["offsets"]
        require((obj["status"] == "answer") == bool(card_ids) == bool(pid), "Missing evidence")
        require((verdict is not None) == bool(pid and (condition == "base" or exact_span)),
                "Verification coverage")
        reference = keys[k]
        match = bool(answer and reference["answer"] and norm(answer) == norm(reference["answer"]))
        arms = ("base", "check") if condition == "base" else ("ask", "literal", "verified")
        full, quote = (votes[card_ids[v]]["label"] if v in card_ids else None
                       for v in ("paragraph", "excerpt"))
        for arm in arms:
            status = disposition(obj["status"], arm, exact_span, verdict)
            delivered = status == "delivered"
            rows.append(dict(model=model, kind=kind, arm=arm, k=k, group=reference["group"],
                             uid=obj["uid"], status=status, delivered=delivered,
                             truncated=generated[obj["uid"]]["stop"] == "length",
                             cards=card_ids, full=full, excerpt=quote, verdict=verdict,
                             exact=delivered and match, harm=delivered and full == "N",
                             benefit=delivered and match and full == "S",
                             unclear=delivered and full == "U",
                             accepted=delivered and location(docs[pid], reference)))
    return rows


def count_labels(rows, field):
    values = Counter(r[field] for r in rows if r[field] is not None)
    return {s: values[s] for s in LABELS}


def tally(rows):
    delivered = [r for r in rows if r["delivered"]]
    support = count_labels(delivered, "full")
    require(sum(support.values()) == len(delivered), "Support mismatch")
    return dict(n=len(rows), delivered=len(delivered), support=support,
                exact=sum(r["exact"] for r in delivered),
                benefit=sum(r["benefit"] for r in delivered),
                accepted=sum(r["accepted"] for r in delivered),
                joint=sum(r["benefit"] and r["accepted"] for r in delivered),
                precision=ratio(support["S"], len(delivered)),
                harm_per_delivery=ratio(support["N"], len(delivered)),
                statuses=Counter(r["status"] for r in rows),
                truncated=sum(r["truncated"] for r in rows),
                excerpts=count_labels(delivered, "excerpt"),
                both_supported=sum(r["full"] == r["excerpt"] == "S" for r in delivered),
                benefit_with_excerpt=sum(r["benefit"] and r["excerpt"] == "S" for r in delivered))


def filter_table(rows, scope):
    """Rows passed into the other model, before applying its verdict."""
    given = [r for r in rows if r["delivered"]]
    require(all(r[scope] and r["verdict"] for r in given), "Missing verifier reading")
    return {s: Counter(r["verdict"] for r in given if r[scope] == s) for s in LABELS}


def spacing_span(quote, body):
    """Unique token sequence, retaining every punctuation mark, case and word."""
    pattern = r"\w+|[^\s\w]"
    src, target = list(re.finditer(pattern, body)), re.findall(pattern, quote)
    if not target:
        return None
    tokens = [t[0] for t in src]
    n = len(target)
    matches = [i for i in range(len(tokens)-n+1) if tokens[i:i+n] == target]
    if len(matches) == 1:
        i, = matches
        return [src[i].start(), src[i+n-1].end()]


def miss_diagnostics(parsed):
    """Post hoc provenance triage only. No transformed text can pass the gate."""
    _, ranks, docs = inputs(OUT)
    result = {}
    for key, obj in parsed.items():
        if not key.startswith("main/ask/") or not obj["quote"] or obj["offsets"] is not None:
            continue
        k = key.split("/")[-1]
        quote, pid = obj["quote"], obj["pid"]
        tokens = norm(quote)
        result[k] = dict(
            spacing_span=spacing_span(quote, docs[pid]["body"]),
            other=[i for i, p in enumerate(ranks[k], 1) if p != pid and quote in docs[p]["body"]],
            normalized=bool(tokens and f" {tokens} " in f" {norm(docs[pid]['body'])} "))
    return result


def bare_nulls(raw, arm):
    return raw.split() == ["null"] * (2 if arm == "base" else 3)


def empty_outputs(parsed, generated):
    """Describe raw empty-context outputs separately from strict delivery."""
    result = {}
    for key, obj in parsed.items():
        kind, arm, k = key.split("/")
        if kind != "empty":
            continue
        raw = generated[obj["uid"]]["raw"]
        if obj["status"] == "unknown":
            label = "valid_refusal"
        elif bare_nulls(raw, arm):
            label = "bare_nulls"
        else:
            label = "inspect"
        result.setdefault(arm, {})[k] = label
    return result


def prompt_changes(parsed, generated):
    """Post hoc, account for every pair including abstentions and parser failures."""
    counts = Counter()
    nulls = Counter()
    for key, base in parsed.items():
        if not key.startswith("main/base/"):
            continue
        ask = parsed[key.replace("main/base/", "main/ask/")]
        for arm, row in (("base", base), ("ask", ask)):
            if bare_nulls(generated[row["uid"]]["raw"], arm):
                nulls[arm] += 1
        if base["status"] == ask["status"] == "answer":
            same = norm(base["answer"]) == norm(ask["answer"])
            counts["same_answer" if same else "different_answer"] += 1
            if same and base["pid"] == ask["pid"]:
                counts["same_answer_and_source"] += 1
        elif base["status"] == "answer":
            counts["only_base"] += 1
        elif ask["status"] == "answer":
            counts["only_ask"] += 1
        else:
            counts["neither"] += 1
    return dict(pairs=counts, bare_nulls=nulls)


def summarize_model(rows, parsed, votes, stats, generated, retrieved):
    panels = defaultdict(list)
    for r in rows:
        panels[r["kind"], r["arm"]].append(r)
    results = {}
    for arm in ARMS:
        for kind, n in PANELS.items():
            require(len({r["k"] for r in panels[kind, arm]}) == len(panels[kind, arm]) == n,
                    "Panel coverage")
        main = panels["main", arm]
        require(Counter(r["group"] for r in main) == QUOTAS, "Wrong strata")
        given = [r for r in main if r["delivered"]]
        sensitivity = {}
        for letter in ("a", "b"):
            counts = [(r["exact"], votes[r["cards"]["paragraph"]][letter]) for r in given]
            sensitivity[letter] = dict(benefit=sum(e and s == "S" for e, s in counts),
                                       harm=sum(s == "N" for _, s in counts))
        results[arm] = dict(main=tally(main),
                            groups={g: tally([r for r in main if r["group"] == g]) for g in QUOTAS},
                            retrieval={g: tally([r for r in main if retrieved[r["k"]] == g])
                                       for g in ("hit", "miss", "null")},
                            controls={p: tally(panels[p, arm]) for p in PANELS if p != "main"},
                            readings=sensitivity)
    quotes = [v for k, v in parsed.items() if k.startswith("main/ask/") and v["quote"]]
    base, final = [results[a]["main"] for a in ("base", "verified")]
    decision = dict(harm_reduced=stats["primary"]["ci"][1] < 0,
                    retains_benefit=base["benefit"] > 0 and 10*final["benefit"] >= 9*base["benefit"],
                    no_empty_deliveries=results["verified"]["controls"]["empty"]["delivered"] == 0)
    misses = miss_diagnostics(parsed)
    spacing = [r for r in panels["main", "ask"] if misses.get(r["k"], {}).get("spacing_span")]
    return dict(arms=results, gates=decision, advance=all(decision.values()),
                nonliteral=misses, spacing_subset=tally(spacing),
                empty_outputs=empty_outputs(parsed, generated),
                prompt_changes=prompt_changes(parsed, generated),
                median_quote_chars=median([len(v["quote"]) for v in quotes]) if quotes else None,
                whitespace_only=sum(v["whitespace_only"] for v in quotes),
                empty_flags={a: [r["k"] for r in panels["empty", a] if r["status"] != "unknown"]
                             for a in ("base", "ask")},
                full_judge=filter_table(panels["main", "base"], "full"),
                quote_judge=filter_table(panels["main", "literal"], "excerpt"),
                literal_matrix={s: count_labels([r for r in panels["main", "literal"]
                                                 if r["delivered"] and r["full"] == s], "excerpt")
                                for s in LABELS})


def runtime(stage):
    data = load(OUT / f"{stage}.json")
    blocks = data["blocks"]
    replies = [r for b in blocks for r in b["results"].values()]
    # The user paused the 7B process during block 71 (one-based). Retain
    # all observations but exclude this entire block from timing statistics.
    excluded = [71] if stage == "gen7" else []
    timed = [b for i, b in enumerate(blocks, 1) if i not in excluded]
    durations = [r["ms"] for b in timed for r in b["results"].values()]
    seconds = sum(b["elapsed_ms"] for b in timed)/1000
    return dict(seconds=round(seconds, 3), calls=len(replies), timed_calls=len(durations),
                untimed_blocks=excluded,
                calls_per_second=ratio(len(durations), seconds) if seconds else None,
                output_tokens=sum(len(r["ids"]) for r in replies),
                latency_ms=percentiles(durations),
                peak_bytes=max((b["peak_bytes"] for b in blocks), default=None))


def snapshot():
    names = [f"{n}.json" for n in ("key", "queries", "ranking", "passages", "index", "excluded",
                                    "parsed-3b", "parsed-7b", *MODELS)]
    names += [f"{stage}-lock.json" for stage in MODELS] + ["audit_a.tsv", "audit_b.tsv"]
    return {name: digest((OUT / name).read_text()) for name in names}


def replay(write=False):
    retrieval = source_check()
    freeze(OUT / "manifest.json", snapshot(), write)
    questions, _, docs = inputs(OUT)
    keys = load(OUT / "key.json")
    cards, sources, links = {}, {}, {}
    for model in POLICY:
        sources[model] = observations(model)
        data, links[model] = cards_for(sources[model][1], questions, docs)
        for k, v in data.items():
            require(cards.setdefault(k, v) == v, "Audit collision")
    votes = readings(cards)
    rows = []
    for model, (generated, parsed, checked) in sources.items():
        rows.extend(evaluate(model, parsed, links[model], checked, generated, votes, docs, keys))
    main = [r for r in rows if r["kind"] == "main"]
    require(len(rows) == 2600 and len(main) == 2000 and {r["k"] for r in main} == keys.keys(),
            "Case count mismatch")
    stats = compute(main)
    retrieved = {k: "null" if keys[k]["group"] == "null" else "hit" if i else "miss"
                 for k, i in retrieval["positions"].items()}
    models = {m: summarize_model([r for r in rows if r["model"] == m], sources[m][1],
                                 votes, stats["models"][m], sources[m][0], retrieved) for m in POLICY}
    distinct = {s: {v[s] for view in links.values() for v in view.values() if s in v}
                for s in ("paragraph", "excerpt")}
    agreement = dict(n=len(cards), matched=sum(v["a"] == v["b"] for v in votes.values()),
                     views={s: dict(n=len(ids), matched=sum(votes[k]["a"] == votes[k]["b"] for k in ids))
                            for s, ids in distinct.items()})
    metrics = dict(retrieval=retrieval, paired=stats, models=models, agreement=agreement,
                   runtime={s: runtime(s) for s in MODELS})
    freeze(OUT / "outcomes.json", rows, write)
    freeze(OUT / "metrics.json", metrics, write)
    print("Replayed", len(rows), "decisions,", sum(v["calls"] for v in metrics["runtime"].values()),
          "calls,", len(cards), "independent evidence pairs", fingerprint(metrics))
    return rows, metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    replay(ap.parse_args().write)
