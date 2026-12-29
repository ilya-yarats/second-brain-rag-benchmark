"""Trace reader citations to ranked notes using the validated, frozen logs."""
import argparse
from collections import Counter

import dataio
import reader
import report
from benchmark import normalize

RESULTS = dataio.ROOT / 'results'
METHODS = ('bm25', 'graph_fusion')


def prediction(case, row):
    """Resolve each citation in its own context. Keep the original output intact."""
    raw, context = row['output'], row['context']
    answer, cited = reader.parse(raw, context)
    return {
        'output': raw, 'answer': answer, 'context': context, 'cited': sorted(cited),
        'exact': normalize(answer) == normalize(case['answer']),
        'sourceMatch': cited == set(case['gold']),
    }


def build_payload():
    """Return JSON-ready cases in fixture order only after validating both runs."""
    _, cases, _, rows, _ = report.score(RESULTS)
    notes, _ = dataio.load()
    return {
        'notes': notes,
        'cases': [case | {m: prediction(case, rows[m][key]) for m in METHODS}
                  for key, case in cases.items()],
    }


def mismatch(case, method):
    """Classify only answerable cases whose answer text matches the label."""
    run = case[method]
    if not case['gold'] or not run['exact'] or run['sourceMatch']:
        return None
    if not run['cited']:
        return 'none'
    if set(run['cited']) < set(case['gold']):
        return 'partial'
    return 'wrong'


def link(case):
    key = case['id']
    return f"[{key}](REPORT.md#{key}--{case['kind']})"


def render(payload):
    cases = [c for c in payload['cases'] if c['gold']]
    bridges = [c for c in cases if c['kind'] == 'bridge']
    lines = [
        '# Citation audit', '',
        'A correct answer can hide a broken chain of evidence. '
        'This audit separates what the reader received from what it cited.', '',
        '## Answer match and citation completeness', '',
        f'Each row partitions {len(cases)} answerable questions. A complete citation set includes '
        'every required note. Extra citations still fail the strict check in the [scorecard](REPORT.md).', '',
        '| Context | Text matches, all cited | Text matches, missing notes | Text differs, all cited | Text differs, missing notes |',
        '|:--|--:|--:|--:|--:|',
    ]
    for m in METHODS:
        counts = Counter((c[m]['exact'], set(c['gold']) <= set(c[m]['cited'])) for c in cases)
        lines.append(f"| `{m}` | {counts[True, True]} | {counts[True, False]} "
                     f"| {counts[False, True]} | {counts[False, False]} |")
    lines += [
        '', '## Two notes needed', '',
        'Each bridge question requires two notes. The first identifies an entity '
        'and the second supplies the requested fact. Each method passes five ranked '
        'notes to the same local reader.', '',
        '| Context | Both notes retrieved | Both notes cited | Exact answer with exact sources |',
        '|:--|--:|--:|--:|',
    ]
    for m in METHODS:
        found = sum(set(c['gold']) <= set(c[m]['context']) for c in bridges)
        cited = sum(set(c['gold']) <= set(c[m]['cited']) for c in bridges)
        passed = sum(c[m]['exact'] and c[m]['sourceMatch'] for c in bridges)
        n = len(bridges)
        lines.append(f'| `{m}` | {found}/{n} | {cited}/{n} | {passed}/{n} |')

    example = next(c for c in bridges if c['id'] == 'b23')
    lines += [
        '', f'**Trace {link(example)}.** Note B17 places Mossrelay recovery drills '
        'in the thistle enclave. Note B19 sets its grace period to 90 minutes. '
        'Read the brackets as positions in each row, starting at one.', '',
        '| Context | Ranked notes | Reader output | Cited | Missing |',
        '|:--|:--|:--|:--|:--|',
    ]
    for m in METHODS:
        run = example[m]
        missing = sorted(set(example['gold']) - set(run['cited']))
        lines.append(f"| `{m}` | {', '.join(run['context'])} | `{report.cell(run['output'])}` "
                     f"| {', '.join(run['cited']) or '—'} | {', '.join(missing) or '—'} |")
    missed = [link(c) for c in bridges
              if all(not set(c['gold']) <= set(c[m]['context']) for m in METHODS)]
    lines += [
        '', 'A separate failure occurs when both methods omit required evidence from '
        'the top five. Cases with this retrieval gap include ' + (', '.join(missed) or 'none') + '.', '',
        '## Matching text with a citation error', '',
        f'The denominator is {len(cases)} answerable questions per run. '
        'Each matching answer with a source error falls in exactly one column.', '',
        '| Context | Exact text | No citation | Partial set | Wrong source | Exact text and sources |',
        '|:--|--:|--:|--:|--:|--:|',
    ]
    for m in METHODS:
        errors = Counter(mismatch(c, m) for c in cases)
        exact = sum(c[m]['exact'] for c in cases)
        passed = sum(c[m]['exact'] and c[m]['sourceMatch'] for c in cases)
        lines.append(f"| `{m}` | {exact} | {errors['none']} | {errors['partial']} "
                     f"| {errors['wrong']} | {passed} |")

    selected = [c for c in cases if mismatch(c, 'graph_fusion')]
    lines += [
        '', f'### Graph fusion · {len(selected)} cases', '',
        '**None** means the answer has no parsed citations. A **partial** set contains '
        'only required sources but omits at least one. '
        'A **wrong** source means at least one unexpected or invalid citation. '
        'The last column compares the same question with BM25.', '',
        '| Case | Reader output | Required | Cited | Error | BM25 error |',
        '|:--|:--|:--|:--|:--|:--|',
    ]
    for c in selected:
        run = c['graph_fusion']
        lines.append(f"| {link(c)} | `{report.cell(run['output'])}` | {', '.join(c['gold'])} "
                     f"| {', '.join(run['cited']) or '—'} | {mismatch(c, 'graph_fusion')} "
                     f"| {mismatch(c, 'bm25') or '—'} |")
    extra = [f"{link(c)} ({mismatch(c, 'bm25')})" for c in cases
             if mismatch(c, 'bm25') and not mismatch(c, 'graph_fusion')]
    if extra:
        lines += ['', 'Additional BM25 cases with matching text and a citation error include '
                  + ', '.join(extra) + '.']
    lines += [
        '', '## Scope and replay', '',
        'The [reader](../reader.py) numbers notes from one within each ranked context. '
        'The [scorer](../benchmark.py) compares case-folded word tokens and the exact '
        'set of cited note IDs. Repeated references count once. A matching set alone '
        'does not establish that a passage supports a claim. The [full report](REPORT.md) '
        'scores abstention separately.', '',
        'These are synthetic questions with a single recorded generation per context '
        'from Qwen2.5 1.5B Instruct (4-bit). The counts describe this fixture only. '
        'They cannot isolate a causal effect of ranking order on the reader.', '',
        'Run `python3 audit.py --check` from the repository root to validate the stored '
        '[rankings](retrieval.json) and [answers](answers.json) and compare this file '
        'with a fresh rendering. Run `python3 audit.py` to regenerate it offline.', '',
    ]
    return '\n'.join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--check', action='store_true', help='fail on missing or stale output')
    args = parser.parse_args(argv)
    path = RESULTS / 'audit.md'
    content = render(build_payload()).encode('utf-8')
    if args.check:
        if not path.is_file() or path.read_bytes() != content:
            raise SystemExit('Missing or stale results/audit.md. Run python3 audit.py.')
    else:
        path.write_bytes(content)


if __name__ == '__main__':
    main()
