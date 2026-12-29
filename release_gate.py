"""Compare a recorded reader candidate with a pinned baseline, without loading a model."""
import argparse
import json
import math
from pathlib import Path

import benchmark
import dataio
import passage_run
import passage_score
import reader
from report import require

CANDIDATE = dataio.ROOT / 'candidate'
P95_FACTOR = 1.10
LABELS = {'em': 'Answer', 'citation_complete': 'All cited', 'citations': 'Exact sources',
          'grounded': 'Both', 'abstain': 'Abstention'}


def milliseconds(value):
    require(type(value) in (int, float) and math.isfinite(value) and 0 < value < 1_000_000,
            'Invalid reader duration')
    return value


def index(rows, baseline):
    """Require one output for every (method, case) with exactly the original five ranks."""
    expected = {(r['method'], r['case']): r['context'] for r in baseline}
    result = {}
    for row in rows:
        key = row['method'], row['case']
        require(key in expected and key not in result, 'Unknown or duplicate result')
        require(row['context'] == expected[key], 'Retrieval context changed')
        require(isinstance(row['output'], str) and row['output'].strip(), 'Empty reader output')
        milliseconds(row['ms'])
        result[key] = row
    require(result.keys() == expected.keys(), 'Missing result')
    return result


def load_candidate(path):
    """The input format is the answers.json produced by reader.py."""
    obj = json.loads(path.read_text(encoding='utf-8'))
    require(obj['dataset'] == dataio.dataset_id(), 'Dataset mismatch')
    return obj['results']


def recorded_runs():
    """The second experiment measured direct and two-stage responses on the same contexts."""
    direct, staged = [], []
    for r in passage_score.build_rows(passage_run.FOLDER):
        key = dict(case=r['id'], method=r['method'], context=r['context'])
        direct.append(dict(key, output=r['replay'], ms=r['direct_ms']))
        duration = milliseconds(r['extract_ms']) + milliseconds(r['generation_ms'])
        staged.append(dict(key, output=r['raw1'], ms=duration, visible_exact=r['valid_cite1']))
    return direct, staged


def compare(cases, baseline, candidate):
    """Evaluate paired changes. A gain elsewhere cannot compensate for a lost pass."""
    before, after = index(baseline, baseline), index(candidate, baseline)
    report = {}
    for method in passage_run.METHODS:
        metrics = {k: {'base': 0, 'new': 0, 'n': 0, 'lost': [], 'gained': []} for k in LABELS}
        losses = {}
        times = [[], []]
        for key, case in cases.items():
            pair = before[method, key], after[method, key]
            for clock, row in zip(times, pair):
                clock.append(row['ms'])
            old, new = [benchmark.generation(r['output'], r['context'], case) for r in pair]
            for name, passed in old.items():
                m = metrics[name]
                m['n'] += 1
                m['base'] += passed
                m['new'] += new[name]
                if passed != new[name]:
                    m['lost' if passed else 'gained'].append(key)
                    if passed:
                        losses.setdefault(key, []).append(LABELS[name])
        p95, new_p95 = (benchmark.percentile(v, .95) for v in times)
        limit = round(p95 * P95_FACTOR, 4)  # recorded samples use millisecond precision to .001
        report[method] = dict(metrics=metrics, losses=losses, p95=p95, new_p95=new_p95,
                              limit=limit, blocked=bool(losses) or new_p95 > limit)
    return report


def markdown(title, report, cases, candidate, selector):
    blocked = any(r['blocked'] for r in report.values())
    lines = [f"# RAG reader gate · {'BLOCK' if blocked else 'PASS'}", '', title, '',
             'Fixed top five · 60 answerable questions and 12 abstentions per method. '
             'A lost check on any question or a reader p95 increase above 10% blocks release.', '',
             '| Context | Check | Baseline | Candidate | Lost | Gained |',
             '|:--|:--|--:|--:|--:|--:|']
    for name, result in report.items():
        for metric, m in result['metrics'].items():
            lines.append(f"| {name} | {LABELS[metric]} | {m['base']}/{m['n']} | "
                         f"{m['new']}/{m['n']} | {len(m['lost'])} | {len(m['gained'])} |")
    if selector:
        lines += ['', 'The historical citation checks resolve IDs against the original five notes. '
                  'After selection, only some notes contributed a sentence to the final prompt. '
                  'Requiring every cited ID to have a visible sentence leaves these exact source sets:', '']
        for name in report:
            count = sum(r['visible_exact'] for r in candidate if r['method'] == name)
            lines.append(f"- {name}: {count}/60")
    lines.extend(['', '## Reader latency from recorded samples', '',
                  '| Context | Baseline p95 | Candidate p95 | Limit | Decision |',
                  '|:--|--:|--:|--:|:--|'])
    for name, r in report.items():
        decision = 'BLOCK' if r['new_p95'] > r['limit'] else 'PASS'
        lines.append(f"| {name} | {r['p95']:.3f} ms | {r['new_p95']:.3f} ms | "
                     f"{r['limit']:.4f} ms | {decision} |")
    if any(r['losses'] for r in report.values()):
        lines.extend(['', '## Regressions by question', '',
                      '| Context | ID | Lost checks | Required | Cited |',
                      '|:--|:--|:--|:--|:--|'])
        by_key = {(r['method'], r['case']): r for r in candidate}
        for name, r in report.items():
            for key, checks in r['losses'].items():
                row = by_key[name, key]
                # Resolve bracket indices against the validated context. Never echo raw model output.
                cited = reader.parse(row['output'], row['context'])[1]
                required = ', '.join(cases[key]['gold']) or '—'
                sources = ', '.join(sorted(cited)) or '—'
                lines.append(f"| {name} | {key} | {', '.join(checks)} | {required} | {sources} |")
    lines += ['', 'Counts overlap across checks. This decision applies to the recorded fixture only.', '']
    return '\n'.join(lines)


def evaluate(path=None, selector=False):
    _, cases, baseline = passage_run.frozen()
    if path is not None:
        candidate = load_candidate(path)
        label = 'Original run vs. supplied reader outputs.'
    else:
        direct, staged = recorded_runs()
        if selector:
            baseline, candidate = direct, staged
            label = 'Direct replay vs. sentence selection plus generation (Experiment 2).'
        else:
            candidate = direct
            label = 'Original run vs. the direct replay recorded in Experiment 2.'
    results = compare(cases, baseline, candidate)
    return markdown(label, results, cases, candidate, selector), int(any(r['blocked'] for r in results.values()))


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument('--candidate', type=Path, help='Path to a reader.py answers.json file')
    mode.add_argument('--selector', action='store_true', help='Replay the two-stage regression')
    parser.add_argument('--markdown', type=Path, help='Also save the decision as Markdown')
    args = parser.parse_args(argv)
    path = args.candidate
    if path is None and not args.selector and CANDIDATE.exists():
        path = CANDIDATE / 'answers.json'
    try:
        output, status = evaluate(path, args.selector)
    except (ValueError, OSError, KeyError, IndexError, TypeError, OverflowError) as error:
        output = ('# RAG reader gate · INVALID\n\n'
                  f'Input validation failed ({type(error).__name__}). '
                  'Check the dataset, contexts, case IDs, timings and run format.\n')
        status = 2
    if args.markdown:
        args.markdown.write_text(output, encoding='utf-8')
    print(output, end='')
    return status


if __name__ == '__main__':
    raise SystemExit(main())
