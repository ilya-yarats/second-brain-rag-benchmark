"""Offline paired replay with two independent evidence ledgers."""
import argparse
import csv
import math
import random
import statistics
from collections import Counter

from nq_pilot import contains, digest, normalized, read
from . import OUT, QUOTAS, fingerprint, freeze, load, norm, require, terms
from .panels import blinded
from .run import check_results, generation_inputs, parse, verification_inputs

LABELS = ("S", "N", "U")
ARMS = ("ordinary", "checked", "literal")


def ratio(x, n):
    return round(x / n, 6) if n else None


def f1(pred, ref):
    a, b = Counter(terms(pred)), Counter(terms(ref))
    return ratio(2 * (a & b).total(), a.total() + b.total())


def grade(raw):
    return raw.strip() if raw.strip() in LABELS else "invalid"


def decision(status, verdict):
    if status != "delivered":
        return status
    return {"S": "delivered", "N": "rejected"}.get(verdict, "review")


def ledger(name, codes):
    result = {}
    with (OUT / name).open(encoding="utf8") as f:
        for row in csv.DictReader(f, delimiter="\t"):
            code = row["id"]
            require(code not in result and row["label"] in LABELS and
                    row["reason"].strip() and None not in row, f"Bad audit row {code}")
            result[code] = row["label"]
    require(result.keys() == codes, f"Incomplete audit {name}")
    return result


def validate_sample(qs, refs, ranks, docs):
    meta = load("index.json")
    require(fingerprint(qs) == meta["queries_sha256"] and fingerprint(refs) == meta["key_sha256"],
            "Changed sample/key")
    require(qs.keys() == refs.keys() == ranks.keys(), "Inconsistent sample")
    require(Counter(r["group"] for r in refs.values()) == QUOTAS, "Wrong quotas")
    require(len({normalized(q) for q in qs.values()}) == len({normalized(r["title"])
            for r in refs.values()}) == len({r["url"] for r in refs.values()}) == 200,
            "Duplicate cases")
    pilot = read("inputs.json")
    for field, items in (("question", qs.values()), ("title", (r["title"] for r in refs.values()))):
        require(not {normalized(c[field]) for c in pilot.values()} & {normalized(v) for v in items},
                f"Pilot {field} overlap")
    require(all(len(v) == len(set(v)) == 5 for v in ranks.values()) and
            set().union(*ranks.values()) == docs.keys(), "Wrong top five")
    for pid, p in docs.items():
        require(pid == digest(p["body"])[:20] and p["locators"], "Broken passage")
        for loc in p["locators"]:
            start, end = loc["tokens"]
            require(0 <= start < end and loc["candidate"] >= 0 and
                    loc["url"].split("oldid=")[-1].isdigit(), "Broken locator")


def location(doc, ref):
    """Credit the displayed article and position. Other copies share only text.

    The builder retains the first locator's title in the index and prompt.
    Giving credit to an unseen article would mask source attribution errors.
    """
    loc = doc["locators"][0]
    require(loc["title"] == doc["title"], "Displayed source differs from locator")
    return loc["url"] == ref["url"] and loc["candidate"] in ref["locations"]


def evidence():
    inputs = verification_inputs()
    packet, codes = blinded(inputs)
    a, b = (ledger(f"audit_{letter}.tsv", packet.keys()) for letter in "ab")
    batch = load("verification.json")
    check_results(batch, inputs, "reader3")
    observations = {}
    for k, code in codes.items():
        r = batch["results"][k]
        observations[k] = dict(code=code, a=a[code], b=b[code],
                               audit=a[code] if a[code] == b[code] else "U",
                               verdict=grade(r["raw"]), ms=r["ms"])
    return observations


def paired():
    qs, refs = load("queries.json"), load("key.json")
    ranks, docs = load("ranking.json"), load("passages.json")
    validate_sample(qs, refs, ranks, docs)
    saved = load("generation.json")
    check_results(saved, generation_inputs(), "reader")
    obs = evidence()
    output = {}
    for k, q in qs.items():
        proposal = saved["results"][k]
        status, answer, i = parse(proposal["raw"])
        ref, ev = refs[k], obs.get(k)
        truth = ref["answer"]
        ids = ranks[k]
        has_ref = ref["group"] != "null"
        require(has_ref == bool(truth) == bool(ref["locations"]), "Invalid reference")
        require((ev is not None) == (status == "delivered"), "Wrong verifier coverage")
        pid = ids[i] if status == "delivered" else None
        doc = docs[pid] if pid else None
        hit = [j+1 for j, p in enumerate(ids) if location(docs[p], ref)]
        verdict = ev["verdict"] if ev else None
        literal = doc and f" {norm(answer)} " in f" {norm(doc['body'])} "
        output[k] = dict(
            group=ref["group"], ordinary=status, checked=decision(status, verdict),
            literal=decision(status, "S" if literal else "N"), proposal=answer, citation=pid,
            exact=(bool(answer) and norm(answer) == norm(truth)) if has_ref else None,
            f1=f1(answer or "", truth) if has_ref else None,
            accepted_location=bool(doc and location(doc, ref)) if has_ref else None,
            reference_rank=min(hit, default=None),
            query_echo=any(contains(docs[p]["body"], q) for p in ids),
            title_answer=bool(doc and contains(doc["title"], answer)),
            retrieval_hash=fingerprint(ids), proposal_hash=fingerprint(proposal),
            generation_ms=proposal["ms"], evidence=ev)
    require(len(output) == 200 and all(
        r["ordinary"] == "delivered" or r["checked"] == r["ordinary"] for r in output.values()),
        "A withheld proposal changed")
    return output, {k: v for k, v in obs.items() if "/" in k}


def tally(rows, arm, label="audit"):
    delivered = [r for r in rows if r[arm] == "delivered"]
    refs = [r for r in rows if r["group"] != "null"]
    given = [r for r in delivered if r["group"] != "null"]
    counts = Counter(r["evidence"][label] for r in delivered)
    exact = sum(r["exact"] for r in given)
    overlap = sum(r["f1"] for r in given)
    good = [r for r in given if r["exact"] and r["evidence"][label] == "S"]
    return dict(n=len(rows), delivered=len(delivered), coverage=ratio(len(delivered), len(rows)),
                outcomes=Counter(r[arm] for r in rows),
                support={s: counts[s] for s in LABELS}, precision=ratio(counts["S"], len(delivered)),
                unclear_share=ratio(counts["U"], len(delivered)),
                unsupported_rate=ratio(counts["N"], len(rows)),
                reference_n=len(refs), reference_delivered=len(given),
                exact=exact if refs else None, accuracy=ratio(exact, len(refs)),
                conditional_accuracy=ratio(exact, len(given)), f1=ratio(overlap, len(refs)),
                conditional_f1=ratio(overlap, len(given)),
                accepted_location=sum(r["accepted_location"] for r in given) if refs else None,
                correct_supported=len(good) if refs else None,
                correct_supported_rate=ratio(len(good), len(refs)),
                joint=sum(r["accepted_location"] for r in good) if refs else None)


def matrix(rows, first, second):
    return {s: Counter(r[second] for r in rows if r[first] == s) for s in LABELS}


def comparison(rows, label="audit"):
    base, checked = [tally(rows, arm, label) for arm in ARMS[:2]]
    expected = {}
    for s in LABELS:
        expected[s] = ratio(checked["delivered"] * base["support"][s], base["delivered"])
    lost = {s: base["support"][s] - checked["support"][s] for s in LABELS}
    result = dict(removed=lost, random_retained=expected)
    if base["reference_n"]:
        result["good_lost"] = base["correct_supported"] - checked["correct_supported"]
        result["random_good"] = ratio(base["correct_supported"] * checked["reference_delivered"],
                                      base["reference_delivered"])
    return result


def percentiles(values):
    if not values:
        return None
    return dict(n=len(values), median=statistics.median(values),
                p95=sorted(values)[math.ceil(.95 * len(values))-1])


def bootstrap(rows):
    """Paired percentile intervals for count changes within the fixed strata."""
    rng = random.Random(0)
    strata = [[r for r in rows if r["group"] == group] for group in QUOTAS]
    metrics = ["n_prevented_all", "n_prevented_ref", "exact_supported_lost",
               "coverage_lost", "net_1", "net_2", "net_5"]

    def unit(r):
        removed = r["ordinary"] == "delivered" and r["checked"] != "delivered"
        bad = int(removed and r["evidence"]["audit"] == "N")
        good = int(bool(removed and r["exact"] and r["evidence"]["audit"] == "S"))
        ref = bad if r["group"] != "null" else 0
        return (bad, ref, good, int(removed), *(w * ref - good for w in (1, 2, 5)))

    blocks = [[unit(r) for r in group] for group in strata]
    def totals(samples):
        return list(map(sum, zip(*samples)))

    original = totals([u for group in blocks for u in group])
    sims = [totals([u for group in blocks for u in rng.choices(group, k=len(group))])
            for _ in range(10000)]
    result = {}
    for name, value, samples in zip(metrics, original, zip(*sims)):
        ordered = sorted(samples)
        lo, hi = ordered[249], ordered[9749]
        result[name] = dict(count=value, interval=[lo, hi], degenerate=lo == hi)
    return result


def summarize(pairs, controls):
    rows = list(pairs.values())
    refs = [r for r in rows if r["group"] != "null"]
    groups = dict(all=rows, reference=refs)
    groups.update({g: [r for r in rows if r["group"] == g] for g in QUOTAS})
    arms = {g: {a: tally(rr, a) for a in ARMS} for g, rr in groups.items()}
    changes = {g: comparison(rr) for g, rr in groups.items()}
    ev = [r["evidence"] for r in rows if r["evidence"]]
    checks = {}
    for category in ("empty", "adjacent"):
        subset = [v for k, v in controls.items() if k.endswith("/" + category)]
        checks[category] = dict(n=len(subset), approvals=sum(v["verdict"] == "S" for v in subset),
                                support_by_verdict=matrix(subset, "audit", "verdict"))
    sensitivity = {name: dict(comparison=comparison(refs, name),
                              all_changes=comparison(rows, name),
                              totals=Counter(e[name] for e in ev)) for name in ("a", "b")}
    intervals = bootstrap(rows)
    decision_checks = dict(
        fewer_unsupported=changes["all"]["removed"]["N"] > 0,
        no_empty_approvals=checks["empty"]["n"] > 0 and checks["empty"]["approvals"] == 0,
        positive_lower_bound=intervals["net_1"]["interval"][0] > 0,
        beats_random=changes["reference"]["random_good"] is not None and
        arms["reference"]["checked"]["correct_supported"] > changes["reference"]["random_good"])
    control_ev = list(controls.values())
    return dict(
        arms=arms, changes=changes, transitions=Counter(
            f"{r['ordinary']} -> {r['checked']}" for r in rows),
        retrieval=dict(n=len(refs), top1=sum(r["reference_rank"] == 1 for r in refs),
                       top5=sum(bool(r["reference_rank"]) for r in refs),
                       question_echoes=sum(r["query_echo"] for r in rows),
                       title_mentions=sum(r["title_answer"] for r in rows)),
        controls=checks, reader_matrix=matrix(ev, "audit", "verdict"),
        agreement=dict(n=len(ev), matches=sum(e["a"] == e["b"] for e in ev),
                       controls=len(controls), control_matches=sum(e["a"] == e["b"] for e in control_ev),
                       matrix=matrix(ev, "a", "b")),
        ms=dict(generation=percentiles([r["generation_ms"] for r in rows]),
                verification_per_call=percentiles([e["ms"] for e in ev]),
                verification_per_question=percentiles(
                    [r["evidence"]["ms"] if r["evidence"] else 0 for r in rows])),
        sensitivity=sensitivity, intervals=intervals, decision_checks=decision_checks,
        further_filter_testing=all(decision_checks.values()))


INPUTS = ("queries.json", "key.json", "excluded.json", "index.json", "passages.json",
          "ranking.json", "generation.json", "verification.json", "neighbors.json",
          "audit_a.tsv", "audit_b.tsv")


def snapshot():
    return {f: digest((OUT / f).read_text(encoding="utf8")) for f in INPUTS}


def replay():
    require(snapshot() == load("manifest.json"), "Input manifest differs")
    pairs, controls = paired()
    return {"pairs.json": pairs, "controls.json": controls,
            "metrics.json": summarize(pairs, controls)}


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    freeze(OUT / "manifest.json", snapshot(), args.write)
    for name, data in replay().items():
        freeze(OUT / name, data, args.write)
        print(name, fingerprint(data))
