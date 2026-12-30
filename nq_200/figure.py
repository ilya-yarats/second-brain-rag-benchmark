"""Render the observed delivery counts as an offline SVG for the Markdown report."""
from . import OUT, load


def render():
    metrics = load("metrics.json")
    counts = metrics["arms"]["all"]["ordinary"]["outcomes"]
    approved = metrics["arms"]["all"]["checked"]["delivered"]
    groups = [("abstained", "Returned UNKNOWN", "#92a7bd"),
              ("malformed", "Failed the citation format", "#c06127"),
              ("delivered", "Reached the verifier", "#006e60")]
    colors = [color for name, _, color in groups for _ in range(counts[name])]
    if len(colors) != 200 or counts["delivered"] != 4 or approved != 1:
        raise ValueError("Revisit figure annotations for a changed sample")
    parts = ['<svg xmlns="http://www.w3.org/2000/svg" width="960" height="462" viewBox="0 0 960 462">',
             '<title>Four out of 200 questions reached the verifier</title>',
             '<desc>165 abstentions, 31 format failures, four valid proposals. '
             'One unsupported answer was approved.</desc>',
             '<rect width="960" height="462" rx="16" fill="#f7f8fa"/>',
             '<g font-family="Helvetica Neue,Arial,sans-serif" fill="#182c43">',
             '<text x="40" y="42" font-size="14" letter-spacing="2" font-weight="bold">'
             'NATURAL QUESTIONS   /   200 QUESTIONS</text>',
             '<text x="40" y="90" font-size="32" font-weight="bold">'
             'Only four answers reached the verifier</text>']
    for i, color in enumerate(colors):
        x, y = 40 + i % 20 * 22, 130 + i // 20 * 22
        parts.append(f'<rect x="{x}" y="{y}" width="17" height="17" rx="3" fill="{color}"/>')
    for i, (key, label, color) in enumerate(groups):
        y = 167 + 69 * i
        parts.extend([f'<rect x="531" y="{y-16}" width="17" height="17" rx="3" fill="{color}"/>',
                      f'<text x="620" y="{y}" font-size="26" text-anchor="end" font-weight="bold">'
                      f'{counts[key]}</text>',
                      f'<text x="641" y="{y}" font-size="19">{label}</text>'])
    parts.extend(['<path d="M40 374H920" stroke="#c1cbd5"/>',
                  '<text x="40" y="415" font-size="19">The verifier passed one unsupported answer '
                  'and withheld the only supported one.</text>', '</g></svg>'])
    return "\n".join(parts) + "\n"


if __name__ == "__main__":
    (OUT / "delivery.svg").write_text(render(), encoding="utf8")
