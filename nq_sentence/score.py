"""Offline paired evaluation for the locked sentence-context study."""
import argparse
from collections import Counter

from nq_200 import QUOTAS, fingerprint, freeze, load, norm, require
from nq_200.score import grade, location
from nq_pilot import digest
from nq_quote.score import PANELS, count_labels, tally
from . import OUT
from .audit import inventory, readings_for
from .design import PREV, PREVIOUS, STAGES, outputs
from .paired import ARMS, MODELS, compute


def decision(original, arm, verdict):
    if original != "answer":
        return original
    if arm == "base" or verdict == "S":
        return "delivered"
    return {None: "invalid_id", "N": "unsupported", "U": "ambiguous",
            "invalid": "invalid_verdict"}[verdict]


def evaluate(model, data, keys, votes):
    src, links, selected, jobs, index, _ = data
    cases, _, docs, old = src
    answers = outputs("judge"+model[0], jobs, index)
    require(not answers.keys() & old.keys(), "Repeated verifier request")
    records = []
    for name, orig in sorted(cases.items()):
        kind, k = name.split("/")
        ref = keys[k]
        loc, choice = links.get(name), index.get(name)
        ids = loc["cards"] if loc else {}
        full_id = ids.get("paragraph")
        full = votes[full_id]["label"] if full_id else None
        match = bool(orig["answer"] and ref["answer"] and norm(orig["answer"]) == norm(ref["answer"]))
        require(bool(full_id) == bool(orig["pid"]) == (orig["status"] == "answer"),
                "Source missing")
        for arm in ARMS:
            scope = "paragraph" if arm == "base" else arm
            view = choice["views"].get(scope) if choice else None
            code = ids.get(scope)
            excerpt = votes[code]["label"] if code else None
            verdict = None
            if view and arm != "base":
                db = old if view["cached"] else answers
                verdict = grade(db[view["uid"]]["raw"])
            status = decision(orig["status"], arm, verdict)
            delivered = status == "delivered"
            require(not delivered or (excerpt and full), "Delivery without evidence")
            records.append(dict(model=model, arm=arm, kind=kind, k=k, group=ref["group"],
                                pid=orig["pid"], answer=orig["answer"], uid=orig["uid"],
                                truncated=orig["truncated"], full_card=full_id, evidence_card=code,
                                offsets=view["offsets"] if view else None,
                                judge=view["uid"] if verdict else None,
                                reused=view["cached"] if verdict else None,
                                verdict=verdict, status=status, delivered=delivered,
                                full=full, excerpt=excerpt, exact=delivered and match,
                                benefit=delivered and match and full == "S",
                                harm=delivered and full == "N", unclear=delivered and full == "U",
                                accepted=delivered and location(docs[orig["pid"]], ref)))
    selections = {k: dict(uid=v["uid"], spans=v["spans"], pid=v["pid"],
                          choice=index[k]["choice"], raw=selected[v["uid"]]["raw"])
                  for k, v in links.items()}
    return records, selections


def check_panels(rows, keys):
    prior = {(r["model"], r["kind"], r["k"], r["arm"]): r
             for r in load(PREV / "outcomes.json") if r["arm"] in ("base", "check")}
    by = {}
    for row in rows:
        key = (row["model"], row["kind"], row["arm"])
        items = by.setdefault(key, {})
        k = row["k"]
        require(k not in items, "Duplicate row")
        items[k] = row
        if row["arm"] in ("base", "paragraph"):
            suffix = "base" if row["arm"] == "base" else "check"
            original = prior[row["model"], row["kind"], k, suffix]
            fields = ["uid", "truncated", "full", "status", "delivered", "exact", "benefit", "harm",
                      "unclear", "accepted"]
            if suffix == "check":
                fields.append("verdict")
            require(all(row[f] == original[f] for f in fields), "Baseline changed")
    require(len(rows) == 2080 and len(by) == 32, "Incomplete comparison")
    for model in MODELS:
        for kind, n in PANELS.items():
            base = by[model, kind, "base"]
            require(len(base) == n and all(by[model, kind, a].keys() == base.keys()
                    for a in ARMS), "Panel mismatch")
            if kind == "main":
                require(keys.keys() == base.keys() and
                        Counter(r["group"] for r in base.values()) == QUOTAS, "Case drift")
    return by


def compare_views(short, long):
    eligible = [k for k in short if short[k]["excerpt"] and long[k]["excerpt"]]
    different = [k for k in eligible if short[k]["offsets"] != long[k]["offsets"]]
    same = set(eligible) - set(different)
    require(all(short[k]["judge"] == long[k]["judge"] and
                short[k]["verdict"] == long[k]["verdict"] for k in same), "Identical view changed")
    return dict(eligible=len(eligible), identical=len(same), different=len(different),
                earlier=tally([short[k] for k in different]), later=tally([long[k] for k in different]),
                before=count_labels([short[k] for k in different], "excerpt"),
                after=count_labels([long[k] for k in different], "excerpt"),
                support_flips=Counter(short[k]["excerpt"]+long[k]["excerpt"] for k in different),
                admitted=sorted(k for k in different if long[k]["delivered"] and not short[k]["delivered"]),
                withheld=sorted(k for k in different if short[k]["delivered"] and not long[k]["delivered"]))


def matched_volume(panels):
    """Expected totals if each arm randomly keeps the smallest volume per stratum."""
    pool = {(a, g): [r for r in rows.values() if r["group"] == g and r["delivered"]]
            for a, rows in panels.items() for g in QUOTAS}
    size = {g: min(len(pool[a, g]) for a in panels) for g in QUOTAS}
    estimates = {}
    for arm in panels:
        estimates[arm] = {field: sum(size[g] * sum(r[field] for r in pool[arm, g])
                                     / len(pool[arm, g]) for g in QUOTAS if size[g])
                          for field in ("benefit", "harm", "unclear")}
    return dict(n=sum(size.values()), size=size, expected=estimates)


def model_metrics(model, by, selections, stats):
    panels = {a: by[model, "main", a] for a in ARMS}
    arms = {}
    for arm in ARMS:
        main = list(panels[arm].values())
        eligible = [r for r in main if r["excerpt"]]
        arms[arm] = dict(main=tally(main), eligible=count_labels(eligible, "excerpt"),
                         verdicts=Counter(r["verdict"] for r in eligible if r["verdict"]),
                         controls={kind: tally(list(by[model, kind, arm].values()))
                                   for kind in PANELS if kind != "main"})
    base = arms["base"]["main"]
    screens = {}
    for arm in ARMS[1:]:
        pair = stats["pairs"][arm+"-base"]
        screens[arm] = dict(fewer=pair["harm"]["ci"][1] < 0,
                            retained=10*arms[arm]["main"]["benefit"] >= 9*base["benefit"] > 0,
                            empty=arms[arm]["controls"]["empty"]["delivered"] == 0)
    primary = stats["pairs"]["neighbors-sentence"]
    better = primary["benefit"]["ci"][0] > 0 and primary["harm"]["ci"][1] <= 0
    comparisons = {a+"-"+b: compare_views(panels[b], panels[a])
                   for a, b in (("neighbors", "sentence"), ("paragraph", "neighbors"),
                                ("paragraph", "sentence"))}
    chosen = [r for k, r in selections.items() if k.startswith("main/")]
    return dict(arms=arms, screens=screens, comparisons=comparisons, better=better,
                matched=matched_volume(panels),
                selection=dict(n=len(chosen), valid=sum(r["choice"] is not None for r in chosen),
                               first=sum(r["choice"] == 1 for r in chosen),
                               single=sum(len(r["spans"]) == 1 for r in chosen),
                               multiple_first=sum(r["choice"] == 1 and len(r["spans"]) > 1
                                                  for r in chosen)))


def replay(write=False):
    panels, fresh, used, old = inventory()
    votes = readings_for(fresh, used, old)
    keys = load(PREV / "key.json")
    rows, selected = [], {}
    for m in MODELS:
        result, selected[m] = evaluate(m, panels[m], keys, votes)
        rows.extend(result)
    by = check_panels(rows, keys)
    stats = compute([r for r in rows if r["kind"] == "main"])
    models = {m: model_metrics(m, by, selected[m], stats["models"][m]) for m in MODELS}
    calls = {s: load(OUT / f"{s}-lock.json")["calls"] for s in STAGES}
    agreement = dict(new=len(fresh), reused=len(used),
                     agreed_new=sum(votes[k]["a"] == votes[k]["b"] for k in fresh),
                     agreed_reused=sum(votes[k]["a"] == votes[k]["b"] for k in used))
    metrics = dict(calls=calls, agreement=agreement, models=models, paired=stats)
    files = ["audit_a.tsv", "audit_b.tsv"] + [stage+suffix for stage in STAGES
                                             for suffix in (".json", "-lock.json")]
    manifest = dict(source=PREVIOUS, inputs={f: digest((OUT / f).read_text()) for f in files})
    for name, body in (("manifest", manifest), ("selections", selected), ("decisions", rows),
                       ("metrics", metrics)):
        freeze(OUT / f"{name}.json", body, write)
    print("Replayed", len(rows), "decisions,", sum(calls.values()), "new calls,", len(votes),
          "distinct evidence cards", fingerprint(metrics))
    return rows, metrics


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    replay(ap.parse_args().write)
