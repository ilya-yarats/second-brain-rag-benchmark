"""Derive the public count tables from the checked study 6–7 observations."""
import argparse
from collections import Counter
from nq_200 import load, require
from . import ARMS, DEV, METHODS, OUT, SEARCH

TITLES = dict(bm25="BM25", dense="MiniLM", hybrid="Fusion", bm25_ce="BM25 + rerank",
              dense_ce="MiniLM + rerank", hybrid_ce="Fusion + rerank")
NAMES = dict(baseline="Baseline", search="Search", check="Check", combined="Combined")


def table(header, rows):
    lines = [header.split("|"), ["---"]+["---:"]*header.count("|"), *rows]
    require(all(len(row) == len(lines[0]) for row in lines), "Unequal columns")
    return "\n".join("| "+" | ".join(map(str, row))+" |" for row in lines)


def ci(field):
    lo, hi = field["ci"]
    return f'{field["count"]} [{lo}, {hi}]'


def page_diagnostics(split, r):
    """Exploratory. Split lost opportunities into wrong page vs wrong passage."""
    key = load((DEV if split == "dev" else OUT) / "key.json")
    ranks = load(SEARCH / f"{split}.json")
    docs = load(SEARCH / f"{split}-evidence.json")
    selected = r["selected"]
    data = {}
    for arm in ("bm25", selected):
        outcomes = {}
        for k, ref in key.items():
            if not ref["answer"]:
                continue
            page = any(docs[p]["locators"][0]["url"] == ref["url"] for p in ranks[arm][k])
            hit = bool(r["positions"][arm][k])
            require(not hit or page, "Passage hit with missing page")
            outcomes[k] = "hit" if hit else "page" if page else "miss"
        data[arm] = outcomes
    transitions = Counter((old, data[selected][k]) for k, old in data["bm25"].items())
    return table("BM25 to selected|Hit|Page only|Page absent", [
        [name, *[transitions[src, dst] for dst in ("hit", "page", "miss")]]
        for src, name in [("hit", "Hit"), ("page", "Page only"), ("miss", "Page absent")]])


def retrieval():
    text = ["# Search results by cohort", "[Interpretation](REPORT.md) · [Protocol](../../docs/plans/nq-v2-release.md)",
            "Only the first locator of each displayed paragraph earns credit. Gains and losses "
            "compare top-five hits with BM25. Intervals use paired question resampling within "
            "reference groups. MRR@5 assigns zero for a miss. An echo is a retrieved paragraph "
            "containing the full normalized question. Echo counts include null questions."]
    for split, name in (("dev", "Development"), ("final", "Transfer")):
        r = load(SEARCH / f"{split}-metrics.json")
        run = load(SEARCH / f"{split}-run.json")
        n = r["methods"]["bm25"]["n"]
        rows = []
        for m in METHODS:
            s = r["methods"][m]
            rows.append([TITLES[m], s["first"], s["hits"], f'{100*s["hits"]/n:.1f}%',
                         f'{s["mrr5"]:.4f}', len(s["added"]), len(s["lost"]), ci(s["delta"]),
                         len(r["echoes"][m])])
        text += [f"## {name} · {n} references",
                 table("Search|Top 1|Top 5|Hit@5|MRR@5|Gains|Losses|Δ [95% CI]|Echoes", rows),
                 "Exploratory diagnostic. Rows describe BM25 and columns the selected method. "
                 "Page only means the correct article revision appeared without the annotated paragraph.",
                 page_diagnostics(split, r),
                 f'{run["queries"]} queries over {run["paragraphs"]:,} paragraphs. '
                 f'The cross-encoder evaluated {run["ce_pairs"]:,} distinct pairs '
                 f'for {run["ce_requests"]:,} requested slots. Truncated inputs included '
                 f'{run["truncated"]["paragraphs"]} paragraphs, {run["truncated"]["queries"]} '
                 f'queries and {run["truncated"]["ce"]} reranking pairs.',
                 table("Recorded work|Seconds", [[k, f"{v:,.2f}"] for k, v in run["seconds"].items()]),
                 f'[Candidates]({split}-candidates.json) · [Rankings]({split}.json) · '
                 f'[Metrics]({split}-metrics.json) · [Run]({split}-run.json)']
    text.append("Joint reranking reuses scores across methods. Recorded wall time on a shared "
                "machine includes overlapping work. It cannot be interpreted as latency for one request.")
    return "\n\n".join(text)+"\n"


def breakdown(arm, panel, observations):
    rows = [r for r in panel if r["kind"] == "main" and r["arm"] == arm]
    bare = [r for r in rows if observations[r["uid"]].split() == ["null", "null"]]
    require(all(r["status"] == "malformed" for r in bare), "Parser drift on bare nulls")
    return [NAMES[arm], len(bare), sum(r["exact"] and r["harm"] for r in rows),
            sum(r["exact"] and r["unclear"] for r in rows),
            sum(r["accepted"] and r["harm"] for r in rows),
            sum(r["benefit"] and not r["accepted"] for r in rows)]


def outcomes(m, rows):
    a = m["arms"]
    p = m["paired"]
    text = ["# Study 7 · Full outcome tables", "[Interpretation](REPORT.md) · [Definitions](README.md) · "
            "[Recorded decisions](decisions.json) · [Metrics](metrics.json)",
            "S = both readings support the answer. N = both find insufficient or contrary evidence. "
            "U = all other pairs. S, N and U sum to deliveries. Risk divides N by deliveries. "
            "Exact denotes the normalized reference answer. Joint requires exact text, support "
            "and a citation to an accepted location. Null pages have no short reference. "
            "A miss or hit is specific to each retrieval method."]
    groups = dict(main="All questions", answer="Reference present", null="No answer on reference page",
                  hit="Reference in top five", miss="Reference outside top five")
    for key, name in groups.items():
        out = []
        for arm in ARMS:
            d = a[arm][key]
            risk = f'{d["risk"]:.1%}' if d["risk"] is not None else "—"
            s = d["support"]
            out.append([NAMES[arm], d["n"], d["delivered"], s["S"], s["N"], s["U"], risk,
                        s["N"]+s["U"], d["accepted"], d["exact"], d["benefit"], d["joint"]])
        text.extend(["## "+name, table("Arm|n|Sent|S|N|U|Risk|N+U|Location|Exact|Exact + S|Joint", out)])
    fields = ("delivered", "unknown", "malformed", "broken", "unsupported", "ambiguous", "invalid_verdict")
    text += ["## Disposition of every proposal",
             "The last three categories count verifier blocks. The classifier's decision can "
             "disagree with the evidence readings. Length stops overlap these columns.",
             table("Arm|Sent|Null|Bad format|Bad ID|Blocked N|Blocked U|Bad verdict|Length",
                   [[NAMES[k], *[a[k]["main"]["statuses"].get(f, 0) for f in fields],
                     a[k]["main"]["length"]] for k in ARMS])]
    raw = {u: r["raw"] for stage in ("baseline", "alternative")
           for b in load(OUT / f"{stage}.json")["blocks"] for u, r in b["results"].items()}
    text += ["## Exploratory checks on format and attribution",
             "Bare nulls are two separate null tokens outside a JSON object. They remain format errors. "
             "The last column counts exact, supported deliveries citing a different location.",
             table("Arm|Bare nulls|Exact + N|Exact + U|Location + N|Other location, exact + S",
                   [breakdown(k, rows, raw) for k in ARMS])]
    text += ["## Paired changes in counts", "Each comparison subtracts the second arm from the first. "
             "Brackets give descriptive 95% percentile intervals from 10,000 stratified draws. "
             "New and lost refer to individual questions, including those where search changed.",
             table("Comparison|Sent|Exact + S|New / lost exact + S|N|New / prevented N|U|N + U",
                   [[key, ci(v["delivered"]), ci(v["benefit"]),
                     f'{v["benefit"]["introduced"]} / {v["benefit"]["lost"]}', ci(v["harm"]),
                     f'{v["harm"]["introduced"]} / {v["harm"]["lost"]}', ci(v["unclear"]),
                     ci(v["harm_or_unclear"])] for key, v in p["pairs"].items()]),
             f'The primary two-sided exact paired test of unsupported deliveries gives p = {p["exact_p"]:.6g}.']
    matched = p["matched"]
    vol = matched["volumes"]
    text += ["## Equal volume and sensitivity",
             f'Random retention within each group would leave {vol["answer"]} deliveries on '
             f'reference questions and {vol["null"]} on nulls in each arm. The first three '
             'columns show expectations under that rule. The last four use all deliveries '
             'and score one reading at a time.',
             table("Arm|Expected exact + S|Expected N|Expected N + U|A exact + S|A N|B exact + S|B N",
                   [[NAMES[k], *[f'{matched["expected"][k][f]:.2f}' for f in ("benefit", "harm", "harm_or_unclear")],
                     *[a[k]["main"]["sensitivity"][l][f] for l in "ab" for f in ("benefit", "harm")]]
                    for k in ARMS])]
    for arm in ("check", "combined"):
        c = Counter((r["verdict"], r["full"]) for r in rows
                    if r["kind"] == "main" and r["arm"] == arm and r["card"])
        text += ["## "+NAMES[arm]+" · Verifier decision by blind grade",
                 table("Verdict|S|N|U", [[v, *[c[v, s] for s in "SNU"]] for v in ("S", "N", "U", "invalid")])]
    pairs = m["evidence"]["pairs"]
    text += ["## Agreement on distinct cards",
             table("A / B|S|N|U", [[l, *[pairs.get(l+r, 0) for r in "SNU"]] for l in "SNU"]),
             "## Recorded generation work",
             table("Stage|Prompts|Batches|Output tokens|Batch seconds|Peak MLX GiB",
                   [[k, v["calls"], v["batches"], v["tokens"], v["seconds"], f'{v["peak_bytes"]/2**30:.2f}']
                    for k, v in m["models"].items()]),
             "Times sum measured batches. Model loading, warmup and scoring are excluded. "
             "The verifier serves both pipelines, with identical requests run once."]
    return "\n\n".join(text)+"\n"


def build(write=False):
    for root, text in [(SEARCH, retrieval()), (OUT, outcomes(load(OUT/"metrics.json"), load(OUT/"decisions.json")))]:
        path = root/"TABLES.md"
        if write and not path.exists():
            with path.open("x", encoding="utf8") as f:
                f.write(text)
        require(path.read_text(encoding="utf8") == text, f"Table drift in {root.name}")
        print(root.name, "tables checked")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    build(ap.parse_args().write)
