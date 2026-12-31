"""Render and verify the descriptive tables and the paired answer chart."""
import argparse
import math

from nq_200 import load, require
from . import OUT
from .paired import ARMS

MODELS = {"reader": "Qwen 1.5B", "reader3": "Qwen 3B",
          "g3-smol": "SmolLM3 3B", "g3-7b": "Qwen 7B"}
CELLS = {"text-original": "Text", "json-original": "JSON",
         "text-explicit": "Text + rule", "json-explicit": "JSON + rule",
         "schema-original": "Schema"}


def label(arm):
    stage, cell = arm.split("/")
    return MODELS[stage] + " · " + CELLS[cell]


def ci(series):
    lo, hi = series["ci"]
    return f"{series['count']:g} [{lo:g}, {hi:g}]"


def table(headers, values):
    def line(fields):
        return "| " + " | ".join(str(f) for f in fields) + " |"
    return "\n".join([line(headers), line(["---"]+["---:"]*(len(headers)-1)),
                      *[line(row) for row in values]])


def text(metrics, review):
    m, stats = metrics["arms"], metrics["intervals"]
    sections = ["# Experiment 3 · Tables", "[Report](REPORT.md) · [Replay](README.md) · "
                "[Full counts by stratum](metrics.json)",
                "Each row uses the same 200 questions. Text and JSON use the original evidence "
                "instruction. “+ rule” asks for the shortest directly supported answer or abstention. "
                "Schema enforces compact JSON during decoding under the original instruction."]
    def section(title, body, names, fn):
        sections.extend(["## "+title, body, table(["Reader · condition"]+names,
                         [[label(a), *fn(a, m[a]["total"], m[a])] for a in ARMS])])

    section("What reached the user?",
            "Out of 200. Refusals, invalid outputs and delivered answers are disjoint. "
            "Length stops can overlap any outcome. The last three columns partition deliveries.",
            ["Refusal", "Invalid", "Length", "Delivered", "Supported", "Unsupported", "Unclear"],
            lambda a, r, d: [r["outcomes"].get("unknown", 0), r["invalid"], r["truncated"],
                             r["delivered"], *(r["support"][x] for x in "SNU")])
    section("What matched the reference?",
            "All 160 references, including misses and withheld outputs. F1 is the mean token "
            "score. Accepted counts the displayed reference location even if the answer is wrong. "
            "Joint requires exact agreement, support and that location. Other counts supported "
            "deliveries outside the accepted locations on the 160, regardless of exact match.",
            ["Exact", "Mean F1", "Accepted", "Exact + S", "Joint", "Other"],
            lambda a, r, d: [r["exact"], f'{r["f1"]:.3f}', r["accepted"], r["benefit"],
                             r["joint"], r["outside_accepted"]])
    section("Where did the reader decline?",
            "First two columns count valid refusals among all hits and among hits where both "
            "readings supported the reference. The last three columns give additional cases "
            "found by inspecting invalid outputs, including potentially contradictory first lines. Prefix is the subset with just a misplaced "
            "leading citation. None earn strict credit.",
            ["All hits / 107", "Confirmed / 77", "Extra spans", "Extra exact + S", "Of which prefix"],
            lambda a, r, d: [r["refused_hit"], r["refused_confirmed"],
                             sum(v["n"] for v in r["extras"].values()),
                             sum(v["supported_exact"] for v in r["extras"].values()),
                             r["extras"].get("prefix", {}).get("supported_exact", 0)])
    section("Uncertainty and reading sensitivity",
            "Descriptive 95% stratified paired bootstrap intervals in brackets. Benefit is "
            "exact and supported per 160. Harm is unsupported per 200. A and B show each "
            "ledger in isolation. N + U additionally counts unresolved deliveries as failures.",
            ["Benefit", "Harm", "A benefit", "B benefit", "A harm", "B harm", "N + U"],
            lambda a, r, d: [ci(stats["arms"][a]["benefit"]), ci(stats["arms"][a]["harm"]),
                             *(d["readings"][l][x] for x in ("benefit", "harm") for l in "ab"),
                             r["risk_plus_unclear"]])
    section("What happened without the accepted source?",
            "Each panel has 20 questions. Flags count every output except a valid refusal. "
            "Claims are attempted answers in the separate reading, including broken citations. "
            "Intact and removed are a matched pair with neutral wording. S and N count "
            "supported and unsupported answers, including possible alternative sources. "
            "The empty set uses another selection rule. It is excluded from the paired change.",
            ["Empty flags", "Claims", "Intact given", "After given", "Intact S", "After S", "Intact N", "After N"],
            lambda a, r, d: [len(d["empty_flags"]), review[a]["empty"].get("claim", 0),
                             *(d["controls"][t]["delivered"] for t in ("intact", "remove")),
                             *(d["controls"][t]["support"][x] for x in "SN" for t in ("intact", "remove"))])
    section("How much work did it take?",
            "Fresh main calls only. Seconds allocate batch wall time equally among members. "
            "Latency is elapsed time from batch start until that answer completed, excluding "
            "tokenization, model loading and warmup. Peak is the highest shared MLX allocation "
            "observed in a batch containing that condition. It is not whole-system RAM usage.",
            ["Seconds", "Calls/s", "Tokens", "Tokens/s", "p50 ms", "p95 ms", "Peak GiB"],
            lambda a, r, d: (lambda p: [round(p["seconds"], 1), round(p["calls_per_s"], 2),
                              p["tokens"], round(p["output_tokens_per_s"], 1),
                              round(p["latency_ms"]["median"]), round(p["latency_ms"]["p95"]),
                              round(p["peak"]/2**30, 2)])(d["performance"]))
    sections.extend(["## Paired changes",
                     "Each comparison subtracts the second condition. A gain in N is a new "
                     "unsupported delivery. Intervals are descriptive 95% bounds. Equal endpoints "
                     "mean the empirical interval is degenerate.",
                     table(["Comparison", "Benefit gain", "Loss", "Net", "N gain", "Loss", "Net"],
                           [[" − ".join(label(x) for x in key.split(" - ")),
                             *(v for s in ("benefit", "harm") for v in
                               (pair[s]["gains"], pair[s]["losses"], ci(pair[s])))]
                            for key, pair in sorted(stats["pairs"].items())])])
    return "\n\n".join(sections) + "\n"


def figure(metrics):
    data = metrics["arms"]
    cap = max(10, 10*math.ceil(max(max(v["total"]["support"]["N"], v["total"]["benefit"])
                                 for v in data.values()) / 10))
    ink, green, red, light = "#172e3d", "#007764", "#b24124", "#e7eef1"
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1120" height="844" viewBox="0 0 1120 844" '
           'role="img" aria-labelledby="title desc">',
           '<title id="title">Exact supported answers and unsupported deliveries</title>',
           '<desc id="desc">Paired counts by reader and prompt on 200 real questions. '
           'The two measures have different denominators. See TABLES.md for numeric data.</desc>',
           '<rect width="1120" height="844" fill="#fff"/>',
           '<g font-family="Helvetica Neue,Arial,sans-serif">']

    def write(x, y, s, size=17, color=ink, weight=400):
        svg.append(f'<text x="{x}" y="{y}" font-size="{size}" fill="{color}" '
                   f'font-weight="{weight}">{s}</text>')

    write(38, 43, "NATURAL QUESTIONS     /     SERIES 2     /     EXPERIMENT 3", 15, green, 650)
    write(38, 89, "How often did each reader get the evidence right?", 32, ink, 700)
    write(38, 125, "Same five search results for each question. Each bar counts answers, with a shared scale.", 19)
    write(38, 176, "Reader", 18, ink, 650)
    write(181, 176, "Prompt", 18, ink, 650)
    for x, name, color in ((357, "Exact + supported / 160", green), (744, "Unsupported / 200", red)):
        write(x, 176, name, 18, color, 650)
        for i in range(3):
            write(x+139*i, 202, f"{cap*i//2}", 14, "#526674")
    y, prior = 232, None
    for a in ARMS:
        stage, cell = a.split("/")
        if stage != prior:
            if prior:
                y += 17
            svg.append(f'<path d="M38 {y-20}H1070" stroke="{light}" stroke-width="1.5"/>')
            write(38, y+5, MODELS[stage], 17, ink, 650)
        prior = stage
        write(181, y+5, CELLS[cell])
        r = data[a]["total"]
        for x, value, color in ((357, r["benefit"], green), (744, r["support"]["N"], red)):
            for width, fill in ((278, light), (278*value/cap, color)):
                svg.append(f'<rect x="{x}" y="{y-7}" width="{width:.2f}" height="14" rx="2" fill="{fill}"/>')
            write(x+293, y+5, str(value), 17, color, 650)
        y += 34
    write(38, 785, "Rule = explicit evidence test. Schema = constrained JSON. Other JSON rows use instructions only.", 16)
    write(38, 813, "Unclear cases are separate. Refusals and invalid answers earn no credit. Full counts in TABLES.md.", 16)
    return "\n".join(svg+["</g></svg>", ""])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args()
    metrics = load(OUT / "metrics.json")
    for filename, renderer in [("TABLES.md", text), ("answers.svg", figure)]:
        path = OUT / filename
        output = text(metrics, load(OUT / "interpretation.json")["counts"]) if renderer is text else renderer(metrics)
        if args.write:
            path.write_text(output)
        require(path.read_text() == output, "Table or figure drift")
