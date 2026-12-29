"""Validate the frozen logs, rescore every question, and write the public scorecard."""
import argparse
import json
import random
from collections import defaultdict
from pathlib import Path
from statistics import mean

from benchmark import averages, generation, percentile, retrieval
from dataio import ROOT, dataset_id, dump, load
from search import methods


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def paired_interval(deltas):
    """Resample projects (blocks of six consecutive questions), preserving pairs."""
    blocks = defaultdict(list)
    for key, value in deltas.items():
        blocks[(key[0], (int(key[1:]) - 1) // 6)].append(value)
    groups = list(blocks.values())
    rng = random.Random(71)
    samples = [mean(v for block in rng.choices(groups, k=len(groups)) for v in block)
               for _ in range(5000)]
    return [round(x, 5) for x in (mean(deltas.values()), percentile(samples, .025),
                                 percentile(samples, .975))]


def profile(times):
    require(all(isinstance(t, (float, int)) and 0 < t < 1e6 for t in times), "Invalid latencies")
    return {key: round(percentile(times, p), 3) for key, p in [('p50_ms', .50), ('p95_ms', .95)]}


def score(folder):
    docs, cases = load()
    queries = {c['id']: c for c in cases}
    retrieval_log = json.loads((folder / 'retrieval.json').read_text())
    reader_log = json.loads((folder / 'answers.json').read_text())
    require(retrieval_log['dataset'] == dataset_id() == reader_log['dataset'], 'Dataset mismatch')
    rankings = retrieval_log['rankings']
    light = methods(docs)
    require(set(rankings) == {*light, 'dense', 'fusion', 'graph_fusion'}, 'Incomplete methods')
    kinds = sorted(set(c['kind'] for c in cases))
    summary = {'dataset': dataset_id(), 'retrieval': {}, 'reader': {}, 'differences': {}}
    rows = {}
    for name, table in rankings.items():
        require(set(table) == set(queries), f'Missing cases for {name}')
        times = retrieval_log['latency_ms'][name]
        require(len(times) == len(cases) * retrieval_log['repeats'], 'Incomplete timings')
        rows[name] = {}
        for i, ranking in table.items():
            require(set(ranking) == set(docs) and len(ranking) == len(docs), 'Not a permutation')
            if name in light:
                require(ranking == light[name](queries[i]['query']), f'Stale baseline {i}')
            rows[name][i] = retrieval(ranking, queries[i]['gold'])
        overall = averages(rows[name].values()) | profile(times)
        slices = {k: averages(rows[name][i] for i in queries if queries[i]['kind'] == k)
                  for k in kinds if k != 'unanswerable'}
        summary['retrieval'][name] = {'overall': overall, 'slices': slices}
    answers = defaultdict(dict)
    for r in reader_log['results']:
        i, name = r['case'], r['method']
        require(name in ('graph_fusion', 'bm25') and i not in answers[name], 'Duplicate or extra answer')
        require(r['context'] == rankings[name][i][:5], f'Wrong context {name}/{i}')
        answers[name][i] = r
    require(set(answers) == {'bm25', 'graph_fusion'}, 'Missing reader')
    scored = {}
    for name, results in answers.items():
        require(set(results) == set(queries), 'Missing answers')
        scored[name] = {i: generation(r['output'], r['context'], queries[i]) for i, r in results.items()}
        summary['reader'][name] = averages(scored[name].values()) | profile([r['ms'] for r in results.values()])
    for table, left, right, metric in [(rows, 'linked', 'weighted', 'hit1'),
                                       (rows, 'graph_fusion', 'bm25', 'complete5'),
                                       (scored, 'graph_fusion', 'bm25', 'grounded')]:
        changes = {i: table[left][i][metric] - table[right][i][metric]
                   for i in queries if metric in table[left][i]}
        summary['differences'][f'{left} minus {right} / {metric}'] = paired_interval(changes)
    return summary, queries, rankings, answers, scored


def percent(x):
    return f'{100*x:.1f}%'


def cell(text):
    return text.replace('|', '&#124;').replace('\n', ' ').replace('<', '&lt;')


def render(folder):
    s, queries, ranks, answers, scored = score(folder)
    lines = ['# Benchmark results', '', '60 answerable questions · 12 abstention checks · 60 linked notes',
             '', '## Retrieval', '', '| Method | Hit@1 | Hit@5 | All@5 | Recall@5 | MRR | nDCG@5 | p50 ms | p95 ms |',
             '|:--|--:|--:|--:|--:|--:|--:|--:|--:|']
    for method, section in s['retrieval'].items():
        r = section['overall']
        row = [method] + [percent(r[k]) for k in ('hit1','hit5','complete5','recall5')]
        row += [f'{r[k]:.3f}' for k in ('rr','ndcg5','p50_ms','p95_ms')]
        lines.append('| ' + ' | '.join(row) + ' |')
    lines += ['', '## Complete evidence in the first five notes by question type', '',
              '| Method | Direct (12) | Paraphrase (24) | Conflict (12) | Bridge (12) |',
              '|:--|--:|--:|--:|--:|']
    for method, section in s['retrieval'].items():
        fields = [percent(section['slices'][k]['complete5']) for k in ('direct','paraphrase','conflict','bridge')]
        lines.append('| ' + ' | '.join([method] + fields) + ' |')
    lines += ['', '## Local reader · Qwen2.5 1.5B Instruct, 4-bit', '',
              'Answer match and citation completeness are independent checks on the same 60 questions. '
              'Answer match compares normalized text. Completeness requires every reference note, '
              'even if the answer differs or the reader cites extra notes. '
              'The exact set check also rejects extra or invalid citations. '
              'Strict pass requires an answer match and the exact set.', '',
              '| Context | Answer match | All required notes cited | Exact citation set | Strict pass | Abstain | p50 ms | p95 ms |',
              '|:--|--:|--:|--:|--:|--:|--:|--:|']
    for method, r in s['reader'].items():
        fields = []
        for key in ('em', 'citation_complete', 'citations', 'grounded', 'abstain'):
            values = [row[key] for row in scored[method].values() if key in row]
            fields.append(f'{sum(values)}/{len(values)} ({percent(r[key])})')
        lines.append('| ' + ' | '.join([method] + fields + [str(r['p50_ms']), str(r['p95_ms'])]) + ' |')
    lines += ['', '## Paired differences', '', 'Percentage points. Percentile intervals resample 12 projects in pairs, '
              '5,000 draws with seed 71. These describe sensitivity to this small fixture.', '',
              '| Difference | Estimate | 95% interval |', '|:--|--:|--:|']
    for key, (diff, lo, hi) in s['differences'].items():
        lines.append(f'| {key} | {diff*100:+.1f} | [{lo*100:+.1f}, {hi*100:+.1f}] |')
    summary_lines = len(lines)
    lines += ['', '## Inspect each prediction', '',
              'Numbers in brackets refer to the context list immediately to the left, starting at 1. '
              'For unanswerable questions only the pass column applies. It requires UNKNOWN without citations.',
              '', '[Source notes](../data/notes.json) · [Questions and labels](../data/cases.json)', '']
    for i, q in queries.items():
        lines += [f"### {i} · {q['kind']}", '', q['query'], '',
                  f"Expected **{q['answer']}** · Evidence {', '.join(q['gold']) or 'none'}", '',
                  '| Method | Context | Raw output | Answer match | All required notes cited | Pass |',
                  '|:--|:--|:--|:--|:--|:--|']
        for method in ('bm25', 'graph_fusion'):
            r = answers[method][i]
            m = scored[method][i]
            checks = ('em', 'citation_complete', 'grounded') if q['gold'] else (None, None, 'abstain')
            flags = ['—' if key is None else 'yes' if m[key] else 'no' for key in checks]
            lines.append(f"| {method} | {', '.join(r['context'])} | {cell(r['output'])} | {' | '.join(flags)} |")
        lines.append('')
    dump(folder / 'summary.json', s)
    (folder / 'REPORT.md').write_text('\n'.join(lines))
    print('\n'.join(lines[:summary_lines]))


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('--out', type=Path, default=ROOT / 'results')
    render(ap.parse_args().out)
