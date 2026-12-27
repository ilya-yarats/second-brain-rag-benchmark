"""Build a compact GitHub-friendly chart directly from the measured scorecard."""
import json
from pathlib import Path

def chart(summary, path):
    count = lambda rate: round(60 * rate)
    rows = [('bm25', 'BM25', '#538bc7'), ('graph_fusion', 'Three-way fusion', '#09786f')]
    svg = ['<svg xmlns="http://www.w3.org/2000/svg" width="1060" height="408" viewBox="0 0 1060 408" role="img" aria-labelledby="title desc">',
           '<title id="title">Evidence coverage and exact answers with citations</title>',
           '<desc id="desc">Paired results for 60 answerable questions. Bars show counts out of 60.</desc>',
           '<rect width="1060" height="408" rx="14" fill="#f6f8fb"/>',
           '<g font-family="system-ui, sans-serif" fill="#122741">',
           '<text x="36" y="48" font-size="26" font-weight="650">Where answers lose their evidence</text>',
           '<text x="36" y="80" font-size="17" fill="#52657c">60 answerable questions  /  5 notes per prompt  /  same local reader</text>']
    for n, (name, label, color) in enumerate(rows):
        x = [636, 755][n]
        svg += [f'<circle cx="{x}" cy="40" r="7" fill="{color}"/>',
                f'<text x="{x+15}" y="46" font-size="17" font-weight="550">{label}</text>']
    for i, label in enumerate(['All required notes in top 5', 'Exact answer', 'Exact answer + citations']):
        y = 124 + i * 94
        svg.append(f'<text x="36" y="{y+25}" font-size="19" font-weight="550">{label}</text>')
        for n, (name, _, color) in enumerate(rows):
            reader = summary['reader'][name]
            value = count([summary['retrieval'][name]['overall']['complete5'], reader['em'], reader['grounded']][i])
            by = y + 30 * n - 6
            svg += [f'<rect x="321" y="{by}" width="600" height="22" rx="4" fill="#e0e7ef"/>',
                    f'<rect x="321" y="{by}" width="{10*value}" height="22" rx="4" fill="{color}"/>',
                    f'<text x="1019" y="{by+18}" font-weight="600" text-anchor="end" font-size="18">{value} / 60</text>']
    svg += ['<text x="36" y="389" fill="#52657c" font-size="15">Each metric uses the same 60 cases. Abstention is scored separately on 12 additional questions.</text>',
            '</g></svg>']
    path.write_text('\n'.join(svg) + '\n')


if __name__ == '__main__':
    results = Path(__file__).resolve().parent / 'results'
    chart(json.loads((results / 'summary.json').read_text()), results / 'evidence.svg')
