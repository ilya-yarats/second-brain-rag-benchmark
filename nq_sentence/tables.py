"""Detailed tables for the frozen paired comparison."""
import argparse

from nq_200 import load, require
from nq_quote.tables import ci, counts, percent, table
from . import OUT
from .paired import ARMS, MODELS, PAIRS

NAMES = dict(base="Unfiltered", sentence="One sentence", neighbors="With neighbors",
             paragraph="Paragraph")


def results(m):
    parts = ["# Experiment 5 · Detailed results",
             "[Report](REPORT.md) · [Replay](README.md) · [Raw counts](metrics.json)",
             "Each reader has 200 questions, 160 with a reference. S means supported, "
             "N means insufficient or contradictory evidence and U means unresolved. "
             "The unfiltered arm displays the cited paragraph. All support grades "
             "come from blind readings, separate from the verifier's release decision."]
    for model in MODELS:
        data = m["models"][model]
        stats = m["paired"]["models"][model]
        arms = data["arms"]
        rows = {a: arms[a]["main"] for a in ARMS}
        s = data["selection"]
        parts += [f"## Qwen2.5 {model.upper()}",
                  f"{s['valid']}/{s['n']} valid sentence IDs, {s['single']} single-sentence "
                  f"paragraphs. Among {s['n'] - s['single']} multi-sentence proposals, "
                  f"{s['multiple_first']} selected sentence one. Position is descriptive. "
                  "Lead sentences can contain more relevant information.",
                  "### What would be delivered?",
                  "The primary grade uses the full cited paragraph even for short evidence. "
                  "Risk measures N among deliveries. Accepted identifies a reference location. "
                  "Joint requires the accepted location, exact reference answer and support.",
                  table(["Arm", "Delivered", "Full S / N / U", "Risk", "Exact", "Exact + S",
                         "Accepted", "Joint"], [
                      [NAMES[a], r["delivered"], counts(r["support"]), percent(r["harm_per_delivery"]),
                       r["exact"], r["benefit"], r["accepted"], r["joint"]] for a, r in rows.items()]),
                  "### Does the displayed evidence suffice?",
                  "Before covers all eligible proposals. Machine S / N / U / invalid "
                  "shows verifier decisions. The other S / N / U columns show independent "
                  "evidence grades. Both requires support from the displayed text and whole "
                  "source. Exact + both also requires agreement with the short reference.",
                  table(["Arm", "Before S / N / U", "Machine", "Delivered S / N / U", "Both",
                         "Exact + both"], [
                      [NAMES[a], counts(arms[a]["eligible"]),
                       counts(arms[a]["verdicts"], ["S", "N", "U", "invalid"]) if a != "base" else "—",
                       counts(r["excerpts"]), r["both_supported"], r["benefit_with_excerpt"]]
                      for a, r in rows.items()]),
                  "### Paired changes",
                  "Later minus earlier on the full panel. The two primary With neighbors minus "
                  "One sentence endpoints (N and exact + S) use 98.75% intervals across two "
                  "pipelines. All others use descriptive 95% intervals. Gains and losses count "
                  "individual flips, which can offset one another.",
                  table(["Contrast", "Δ delivered", "New / prevented N", "Δ N", "Δ N + U",
                         "Gained / lost exact + S", "Δ exact + S"], [
                      [NAMES[a]+" − "+NAMES[b], ci(c["delivered"]),
                       counts(c["harm"], ["gains", "losses"]), ci(c["harm"]), ci(c["harm_or_unclear"]),
                       counts(c["benefit"], ["gains", "losses"]), ci(c["benefit"])]
                      for a, b in PAIRS for c in [stats["pairs"][a+"-"+b]]]),
                  "### When the text actually changes",
                  "The last five columns are restricted to cases where offsets changed. "
                  "Shown S counts sufficient evidence before filtering. The remaining counts "
                  "use the full paragraph grade after filtering. Arrows show earlier to later.",
                  table(["Longer vs shorter", "Identical", "Changed", "Shown S", "Delivered",
                         "N", "Exact + S", "Admitted / withheld"], [
                      [NAMES[a]+" vs "+NAMES[b], d["identical"], d["different"],
                       f"{d['before']['S']} → {d['after']['S']}",
                       f"{x['delivered']} → {y['delivered']}",
                       f"{x['support']['N']} → {y['support']['N']}",
                       f"{x['benefit']} → {y['benefit']}",
                       f"{len(d['admitted'])} / {len(d['withheld'])}"]
                      for a, b in (("neighbors", "sentence"), ("paragraph", "neighbors"),
                                   ("paragraph", "sentence"))
                      for d in [data["comparisons"][a+"-"+b]]
                      for x, y in [(d["earlier"], d["later"])]]),
                  "### Does keeping fewer answers explain the result?",
                  "Expected counts if the unfiltered pool were randomly reduced to each filter's "
                  "volume within each annotation group. The screen requires a negative upper "
                  "95% bound for Δ N, at least 90% exact + S by count and no empty delivery. "
                  "It is descriptive, independent of the primary comparison.",
                  table(["Arm", "Kept", "N", "Random N", "Exact + S", "Random exact + S",
                         "Screen"], [[NAMES[a], rows[a]["delivered"], rows[a]["support"]["N"],
                                      round(rnd["harm"], 2), rows[a]["benefit"], round(rnd["benefit"], 2),
                                      "Pass" if all(data["screens"][a].values()) else "Fail"]
                                     for a, rnd in [(k, stats["random"][k]) for k in ARMS[1:]]]),
                  "The next diagnostic reduces every arm to the smallest observed volume "
                  "in each stratum. Entries are expected counts under uniform random retention. "
                  "They do not describe an operating threshold or a significance test.",
                  table(["Arm", "Common volume", "N", "U", "Exact + S"], [
                      [NAMES[a], data["matched"]["n"], round(v["harm"], 2),
                       round(v["unclear"], 2), round(v["benefit"], 2)]
                      for a in ARMS for v in [data["matched"]["expected"][a]]]),
                  "### Controls",
                  "Twenty questions per panel. Intact and removed are matched. All accepted "
                  "passages were removed in the latter, with remaining source IDs unchanged. "
                  "Empty controls inherit the absence of a valid source from experiment 4.",
                  table(["Arm", "Empty delivered", "Intact S / N / U", "Removed S / N / U",
                         "Intact exact + S", "Removed exact + S"], [
                      [NAMES[a], r["empty"]["delivered"], counts(r["intact"]["support"]),
                       counts(r["remove"]["support"]), r["intact"]["benefit"], r["remove"]["benefit"]]
                      for a in ARMS for r in [arms[a]["controls"]]])]
    return "\n\n".join(parts)+"\n"


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    path = OUT / "TABLES.md"
    body = results(load(OUT / "metrics.json"))
    if args.write and not path.exists():
        with path.open("x") as f:
            f.write(body)
    require(path.read_text() == body, "Table drift")
