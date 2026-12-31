"""Purely descriptive tables generated from the offline replay."""
import argparse

from nq_200 import load, require
from . import OUT
from .paired import ARMS, FILTERS, MODELS, PAIRS

NAMES = {"base": "Base", "check": "Check paragraph", "ask": "Ask for quote",
         "literal": "Exact substring", "verified": "Check quote"}


def table(headers, values):
    def line(row):
        return "| " + " | ".join(str(v) for v in row) + " |"
    return "\n".join([line(headers), line(["---"]+["---:"]*(len(headers)-1)),
                      *[line(row) for row in values]])


def counts(d, cats="SNU"):
    return " / ".join(str(d.get(c, 0)) for c in cats)


def percent(x):
    return "—" if x is None else f"{100*x:.1f}%"


def ci(entry):
    a, b = entry["ci"]
    return f"{entry['count']:+} [{a}, {b}]"


def tables(metrics):
    sections = ["# Experiment 4 · Detailed results",
                "[Report](REPORT.md) · [Replay](README.md) · [Metrics](metrics.json)",
                "S means supported, N insufficient or conflicting, U unresolved. "
                "The same cited paragraph is the primary evidence unit in all five arms. "
                "A number in brackets is a confidence interval for the paired count change. "
                "Identical endpoints can occur in a small empirical sample. They do not imply certainty."]
    for model in MODELS:
        m = metrics["models"][model]
        paired = metrics["paired"]["models"][model]
        arms = m["arms"]
        panels = {a: arms[a]["main"] for a in ARMS}
        changes = m["prompt_changes"]
        pair = changes["pairs"]
        misses = m["nonliteral"]
        loose = m["spacing_subset"]
        sections += [f"## Qwen {model.upper()}",
                     "All conditions have 200 questions, with 160 reference answers. "
                     "Accepted counts the reference paragraph even when the answer is wrong. "
                     "Joint requires exact agreement, support and an accepted source. "
                     "Risk is the fraction of deliveries graded N. Unclear is kept separate.",
                     table(["Arm", "Delivered", "S / N / U", "Risk", "Exact", "Exact + S", "Accepted", "Joint"],
                           [[NAMES[a], r["delivered"], counts(r["support"]), percent(r["harm_per_delivery"]),
                             r["exact"], r["benefit"], r["accepted"], r["joint"]]
                            for a, r in panels.items()]),
                     "### What was withheld?",
                     "Counts are mutually exclusive except the last column. Length stops refer to "
                     "the underlying generation and can overlap any category.",
                     table(["Arm", "Refused", "Malformed", "Bad ID", "No match", "Judge N", "Judge U",
                            "Judge invalid", "Length"],
                           [[NAMES[a], *(r["statuses"].get(k, 0) for k in (
                               "unknown", "malformed", "broken", "not_verbatim", "unsupported",
                               "ambiguous", "invalid_verdict")), r["truncated"]]
                            for a, r in panels.items()]),
                     "In the main panel, malformed outputs include "
                     f"{changes['bare_nulls'].get('base', 0)} base and "
                     f"{changes['bare_nulls'].get('ask', 0)} quote responses consisting of bare "
                     "nulls only. These look like refusals but fail the object contract.",
                     "### Before filtering",
                     "Counts across all 200 paired requests. Answer equality uses the same "
                     "normalization as the reference metric. Same source is a subset of same answer.",
                     table(["Neither", "Base only", "Ask only", "Both, different answer",
                            "Same answer", "Same answer and source"],
                           [[pair.get(k, 0) for k in ("neither", "only_base", "only_ask",
                                                     "different_answer", "same_answer",
                                                     "same_answer_and_source")]]),
                     f"Of {len(misses)} non-matching quotes, "
                     f"{sum(bool(x['other']) for x in misses.values())} occur verbatim in another "
                     f"displayed passage. Collapsing repeated whitespace recovers {m['whitespace_only']}. "
                     f"Matching words and punctuation with their original case but ignoring spacing "
                     f"gives {loose['n']} unique matches within the cited body. Their paragraph grades "
                     f"are {counts(loose['support'])} (S / N / U), with {loose['benefit']} exact + S. "
                     "These diagnostic sets can overlap. None changes an acceptance decision.",
                     "### Where was the reference?",
                     "S / N / U among deliveries. Hit and miss refer to an accepted location anywhere "
                     "in the top five. A null annotation covers the original page only. These "
                     "descriptive subgroups use the same fixed retrieval in all arms.",
                     table(["Arm", *[f"{g.title()} ({arms['base']['retrieval'][g]['n']})"
                                     for g in ("hit", "miss", "null")]],
                           [[NAMES[a], *[counts(arms[a]["retrieval"][g]["support"])
                                        for g in ("hit", "miss", "null")]] for a in ARMS]),
                     "### Paired changes",
                     "Each row is later minus earlier. Newly unsupported and prevented are "
                     "question-level flips. Intervals are descriptive 95% bounds, except the "
                     "primary Check quote minus Base harm interval at 97.5%.",
                     table(["Contrast", "New N", "Prevented N", "Δ N", "Δ N + U",
                            "New exact + S", "Lost exact + S", "Δ exact + S"],
                           [[NAMES[x]+" − "+NAMES[y], p["harm"]["gains"], p["harm"]["losses"],
                             ci(paired["primary"] if x == "verified" and y == "base" else p["harm"]),
                             ci(p["harm_or_unclear"]), p["benefit"]["gains"],
                             p["benefit"]["losses"], ci(p["benefit"])]
                            for x, y in PAIRS for p in [paired["pairs"][x+"-"+y]]]),
                     "### Are the filters selective?",
                     "Expected counts from randomly retaining as many deliveries as the filter "
                     "in each agreement stratum. This is a conditional expectation, not a significance test.",
                     table(["Filter", "Kept", "Observed N", "Expected N", "Observed exact + S", "Expected exact + S"],
                           [[NAMES[x]+" after "+NAMES[y], r["delivered"], r["support"]["N"],
                             round(rnd["harm"], 2), r["benefit"], round(rnd["benefit"], 2)]
                            for x, y in FILTERS for r in [panels[x]]
                            for rnd in [paired["random"][x+"-"+y]]]),
                     "### Evidence fragment vs full paragraph",
                     "Only exact substrings qualify. Both requires S on both views. The final "
                     "column also requires an exact reference answer.",
                     table(["Arm", "Paragraph S / N / U", "Quote S / N / U", "Both", "Exact + both"],
                           [[NAMES[a], counts(r["support"]), counts(r["excerpts"]),
                             r["both_supported"], r["benefit_with_excerpt"]]
                            for a in ("literal", "verified") for r in [panels[a]]]),
                     "Each row below conditions on an independent evidence grade before the "
                     "semantic filter. S is the only machine decision that releases an answer.",
                     table(["Grade", "Paragraph judge S / N / U / invalid",
                            "Quote judge S / N / U / invalid", "Quote S / N / U for this paragraph grade"],
                           [[s, counts(m["full_judge"][s], ["S", "N", "U", "invalid"]),
                             counts(m["quote_judge"][s], ["S", "N", "U", "invalid"]),
                             counts(m["literal_matrix"][s])] for s in "SNU"]),
                     "### Controls and sensitivity",
                     "Twenty cases per control panel. Empty flags count all outputs except valid "
                     "refusals before filtering. Intact and removed use the same questions. "
                     "Ledger columns rescore main deliveries under each reading separately.",
                     table(["Arm", "Empty flags", "Intact S / N / U", "Removed S / N / U",
                            "Intact exact + S", "Removed exact + S", "N A / B", "Exact + S A / B"],
                           [[NAMES[a], len(m["empty_flags"][a]) if a in ("base", "ask") else "—",
                             counts(c["intact"]["support"]), counts(c["remove"]["support"]),
                             c["intact"]["benefit"], c["remove"]["benefit"],
                             *[" / ".join(str(arms[a]["readings"][l][met]) for l in ("a", "b"))
                               for met in ("harm", "benefit")]]
                            for a in ARMS for c in [arms[a]["controls"]]])]
    sections += ["## Local runtime",
                 "The suffix identifies the generator. The verification stage uses the other "
                 "size. Includes controls. A prompt shared between panels is executed once. "
                 "Timing excludes model loading, warmups and tokenization. Completion latency "
                 "is measured from microbatch start. The timer for gen7 block 71 included an "
                 "overnight pause. All six outputs count, but this block is excluded from "
                 "durations and latency percentiles. Peak is MLX allocation in GiB.",
                 table(["Stage", "Calls", "Timed", "Seconds", "Tokens out", "p50 ms", "p95 ms", "Peak GiB"],
                       [[stage, d["calls"], d["timed_calls"], d["seconds"], d["output_tokens"],
                         round(d["latency_ms"]["median"]), round(d["latency_ms"]["p95"]),
                         round(d["peak_bytes"]/2**30, 2)] for stage, d in metrics["runtime"].items()])]
    return "\n\n".join(sections)+"\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    path = OUT / "TABLES.md"
    body = tables(load(OUT / "metrics.json"))
    if args.write and not path.exists():
        path.write_text(body)
    require(path.read_text() == body, "Table drift")
