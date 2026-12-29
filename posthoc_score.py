"""Rescore post-answer evidence and its deletion controls offline."""
import argparse
import json
from pathlib import Path

import posthoc_run as run
from bridge_score import table
from pointer_score import grade
from report import paired_interval, require

ARMS = {'original': 'Original', 'literal': 'Literal', 'pair': 'Linked', 'reader': 'Second pass'}
METHODS = {'graph_fusion': 'Hybrid', 'bm25': 'BM25'}
SCORES = ('em', 'citation_complete', 'citations', 'grounded', 'sentence_joint', 'abstain')


def predictions(folder, source, size):
    log = json.loads((folder / f'{size}.json').read_text())
    rows = log.pop('rows')
    plan = run.jobs(source, size)
    require(log == run.metadata(size), 'Changed run settings or data')
    require(isinstance(rows, list) and len(rows) == len(plan), 'Incomplete generation')
    result = {}
    for (key, _), row in zip(plan, rows, strict=True):
        require(type(row) is dict and set(row) == {'prompt', 'raw'} and row['prompt'] == key
                and type(row['raw']) is str, 'Missing, changed or reordered prompt')
        result[key] = row['raw']
    return result


def score(row, selected, status, raw):
    require(set(selected) <= row['sentences'].keys(), 'Outside visible evidence')
    cited = sorted({s.split('.')[0] for s in selected})
    arm = dict(raw=raw, selected=selected, cited=cited, status=status)
    result = grade(arm | dict(text=row['text'], lookup=list(row['sentences'])), row, row['key'])
    return arm | {key: result[key] for key in SCORES}


def evaluate(notes, r, ctx, dropped, outputs):
    frozen = r['arms']['sentences']
    text = frozen['text']
    titles, sentences = run.visible(notes, ctx)
    query = r['query']
    row = {k: r[k] for k in ('model', 'method', 'id', 'kind', 'query', 'answer', 'gold', 'key')}
    row.update(text=text, context=ctx, titles=titles, sentences=sentences, arms={})
    arms = row['arms']
    if dropped is None:
        require(frozen['lookup'] == list(sentences), 'Changed citation numbering')
        arms['original'] = {k: frozen[k] for k in ('raw', 'status', 'selected', 'cited', *SCORES)}
    else:
        row.update(dropped=dropped, role='link' if dropped == r['gold'][0] else 'fact')
    literal, pair = run.select(query, text, titles, sentences)
    for name, selected in (('literal', literal), ('pair', pair)):
        status = 'ok' if selected else 'no_match' if run.eligible(text) else 'skipped'
        arms[name] = score(row, selected, status, None)
    raw = None
    if run.eligible(text):
        msg = run.prompt(notes, ctx, query, text)
        row['prompt'] = run.prior.fingerprint(msg)
        raw = outputs[row['prompt']]
    selected, status = run.decode(raw, list(sentences))
    arms['reader'] = score(row, selected, status, raw)
    require(all(a['em'] == frozen['em'] for a in arms.values()), 'Answer score changed')
    return row


def replay(folder):
    source = run.frozen()
    rows, controls = [], []
    for size in run.INPUTS:
        outputs = predictions(folder, source, size)
        for r, ctx, dropped in run.proposals(source, size):
            row = evaluate(source['notes'], r, ctx, dropped, outputs)
            (controls if dropped else rows).append(row)
    return rows, controls


def deletion_counts(rows, arm):
    offered = [r for r in rows if r['arms'][arm]['selected']]
    return dict(total=len(rows), offered=len(offered),
                multiple=sum(len(r['arms'][arm]['cited']) > 1 for r in offered),
                correct=sum(r['arms'][arm]['em'] for r in rows),
                offered_correct=sum(r['arms'][arm]['em'] for r in offered),
                skipped=sum(r['arms'][arm]['status'] == 'skipped' for r in rows),
                invalid=sum(r['arms'][arm]['status'] in ('invalid_id', 'malformed') for r in rows),
                unknown=sum(r['arms'][arm]['status'] == 'unknown' for r in rows),
                no_match=sum(r['arms'][arm]['status'] == 'no_match' for r in rows))


def counts(rows, controls, arm):
    answerable = [r for r in rows if r['gold']]
    bridge = [r for r in answerable if len(r['gold']) == 2]
    require(len(rows) == 72 and len(answerable) == 60 and len(bridge) == 12, 'Changed sample')
    stats = {k: sum(bool(r['arms'][arm][k]) for r in rows) for k in SCORES}
    wrong = [r for r in answerable if not r['arms'][arm]['em'] and r['arms'][arm]['selected']]
    deltas = {r['id']: int(r['arms'][arm]['grounded']) - int(r['arms']['original']['grounded'])
              for r in answerable}
    stats.update(
        single_joint=sum(r['arms'][arm]['grounded'] for r in answerable if len(r['gold']) == 1),
        bridge_joint=sum(r['arms'][arm]['grounded'] for r in bridge),
        bridge_em=sum(r['arms'][arm]['em'] for r in bridge),
        bridge_complete=sum(r['arms'][arm]['citation_complete'] for r in bridge),
        bridge_sentence_joint=sum(r['arms'][arm]['sentence_joint'] for r in bridge),
        cited_mismatch=len(wrong),
        newly_cited_mismatch=[r['id'] for r in wrong if not r['arms']['original']['selected']],
        cited_unsupported=sum(not r['gold'] and bool(r['arms'][arm]['selected']) for r in rows),
        invalid=sum(r['arms'][arm]['status'] in ('invalid_id', 'malformed') for r in rows),
        skipped=sum(r['arms'][arm]['status'] == 'skipped' for r in rows),
        gains=[i for i, d in deltas.items() if d > 0], losses=[i for i, d in deltas.items() if d < 0],
        delta=paired_interval(deltas) if arm != 'original' else [0, 0, 0])
    if arm != 'original':
        stats['missing'] = {role: deletion_counts([r for r in controls if r['role'] == role], arm)
                            for role in ('link', 'fact')}
    return stats


def summarize(rows, controls):
    result = {}
    for size in run.INPUTS:
        result[size] = {}
        for method in METHODS:
            group = [r for r in rows if (r['model'], r['method']) == (size, method)]
            probes = [r for r in controls if (r['model'], r['method']) == (size, method)]
            result[size][method] = {a: counts(group, probes, a) for a in ARMS}
    return result


def alternatives():
    """Exploratory stress test. Both candidate spans exist, only one matches the link."""
    import bridge_run

    cases = [r for r in bridge_run.design() if r['scope'] == 'control'
             and r['style'] == 'direct' and r['arm'] in bridge_run.PRIMARY]
    choices = {}
    for r in cases:
        choices.setdefault(r['id'], set()).add(r['target'])
    rows = []
    for r in cases:
        docs = {n['id']: n for n in r['context']}
        titles, sentences = run.visible(docs, list(docs))
        expected = [list(docs)[i-1] for i in r['gold']]
        other, = choices[r['id']] - {r['target']}
        for correct, text in ((True, r['target']), (False, other)):
            literal, pair = run.select(r['query'], text, titles, sentences)
            require(literal and literal[0].split('.')[0] == expected[1], 'Missing lookup span')
            rows.append(dict(id=r['id'], variant=r['arm'], text=text, correct=correct,
                             expected=expected, selected=pair, quotes=[sentences[s] for s in pair],
                             exact={s.split('.')[0] for s in pair} == set(expected)))
    require(len(rows) == 96, 'Changed alternative count')
    return rows


def numeric_fallback(text, sentences):
    """Only fill an empty selection when a leading integer has one matching sentence."""
    from citation_score import number_check, number_tokens

    words = number_tokens(text)
    if not words or not words[0].isdigit():
        return []
    hits = [s for s, body in sentences.items() if number_check(text, [s], {s: dict(body=body)})]
    return hits if len(hits) == 1 else []


def sensitivity(rows):
    """Exploratory comparison using the existing integer spelling audit for every arm."""
    from report import integer_match

    result = []
    for size in reversed(run.INPUTS):
        for method in METHODS:
            group = [r for r in rows if (r['model'], r['method']) == (size, method)]
            stats = dict(model=size, method=method, answer=0, joint={a: 0 for a in ARMS},
                         recovered=[], fallback_joint=0, fallback_exact=0,
                         fallback_strict=0, fallback_unsupported=0, additions=[])
            for r in group:
                linked = r['arms']['pair']
                more = [] if linked['selected'] else numeric_fallback(r['text'], r['sentences'])
                after = score(r, more, 'ok', None) if more else linked
                match = bool(r['gold']) and integer_match(r['arms']['original']['raw'], r['answer'])
                stats['answer'] += match
                for a in ARMS:
                    stats['joint'][a] += int(match and r['arms'][a]['citations'])
                stats['fallback_joint'] += int(match and after['citations'])
                stats['fallback_exact'] += bool(after['citations'])
                stats['fallback_strict'] += bool(after['grounded'])
                stats['fallback_unsupported'] += not r['gold'] and bool(after['selected'])
                if more:
                    stats['additions'].append(dict(id=r['id'], selected=more, match=match,
                                                   exact=after['citations']))
                    if match and after['citations']:
                        stats['recovered'].append(r['id'])
            result.append(stats)
    return result



def report(stats, stress, calls, numeric):
    lines = ['# Experiment 10 · Choosing citations after generation', '',
             '[Design and findings](../../EXPERIMENT-10.md) · [Compare a case](review.html) · '
             '[Counts](metrics.json) · [Primary rows](observations.json) · '
             '[Deletions](controls.json) · [Alternative proposals](alternatives.json)', '',
             'The text comes from Experiment 4 in sentence mode. Every method sees the same '
             'proposed answer and retrieval. Original uses the existing references. Literal picks '
             'the first matching span. Linked adds a question-based search for a connecting sentence. '
             'Second pass asks the original reader to verify the proposal. Each setting reuses '
             'the same questions. Counts describe this development set.', '']
    for size in reversed(run.INPUTS):
        for method, name in METHODS.items():
            scores = stats[size][method]
            lines += [f'## {size} · {name}', '']
            table(lines, ['Selection', 'Answer /60', 'All notes /60', 'Exact notes /60',
                          'Joint /60', 'Joint single /48', 'Joint pair /12', 'Joint sentences /60',
                          'Clean refusal /12'],
                  ([ARMS[a], d['em'], d['citation_complete'], d['citations'], d['grounded'],
                    d['single_joint'], d['bridge_joint'], d['sentence_joint'], d['abstain']]
                   for a, d in scores.items()))
            lines += ['Joint requires the reference text and exactly the required notes. '
                      'Joint sentences requires the exact sentence IDs as well. All notes allows extras. '
                      'The next table isolates the 12 two-note questions.', '']
            table(lines, ['Selection', 'Answer', 'Both notes', 'Joint notes', 'Joint sentences'],
                  ([ARMS[a], d['bridge_em'], d['bridge_complete'], d['bridge_joint'],
                    d['bridge_sentence_joint']] for a, d in scores.items()))
            lines += ['### Changes against Original', '',
                      'Paired change in joint passes out of 60, in percentage points. '
                      'The 95% interval resamples 12 project blocks 5,000 times.', '']
            for a, d in list(scores.items())[1:]:
                diff, lo, hi = [100 * value for value in d['delta']]
                lines += [f"- **{ARMS[a]}** {diff:+.1f} pp [{lo:+.1f}, {hi:+.1f}]. "
                          f"Gained {', '.join(d['gains']) or 'none'}. "
                          f"Lost {', '.join(d['losses']) or 'none'}."]
            lines += ['', '### Risk of attaching evidence to a bad proposal', '',
                      'Count rows with at least one valid reference. Text mismatch includes '
                      'formatting differences. Newly cited means the original had no valid quote. '
                      'Invalid and skipped use all 72 rows.', '']
            table(lines, ['Selection', 'Cited mismatch', 'Newly cited mismatch',
                          'Cited unanswerable /12', 'Invalid', 'Skipped'],
                  ([ARMS[a], f"{d['cited_mismatch']}/{60-d['em']}",
                    ', '.join(d['newly_cited_mismatch']) or '—', d['cited_unsupported'],
                    d['invalid'], d['skipped']] for a, d in scores.items()))
            lines += ['### Missing evidence', '',
                      'Remove one required note at a time where both were retrieved. '
                      'Both the proposal and its original text grade stay frozen. '
                      'Any reference can still be partial. Two or more notes necessarily include '
                      'a substitute. Only an explicit UNKNOWN counts as a reader refusal.', '']
            table(lines, ['Removed', 'Selection', 'Any reference', 'On matching texts',
                          'Two or more notes', 'No span', 'UNKNOWN', 'Invalid', 'Skipped'],
                  ([role, ARMS[a], f"{m['offered']}/{m['total']}",
                    f"{m['offered_correct']}/{m['correct']}", m['multiple'], m['no_match'],
                    m['unknown'], m['invalid'], m['skipped']]
                   for role in ('link', 'fact') for a, d in scores.items() if 'missing' in d
                   for m in [d['missing'][role]]))
    lines += ['## Additional check with two plausible spans', '',
              'After observing failures on deletion, reuse the 12 constructed questions from '
              '[Experiment 6](../../EXPERIMENT-6.md) with four versions each. Both possible '
              'answers occur in the lookup. Feed each candidate separately to the frozen Linked '
              'selector. These are deliberately supplied candidates, outside the reader runs. '
              'The same two note IDs are relevant to the question even when the proposed '
              'answer contradicts them.', '']
    table(lines, ['Proposal', 'Any reference /48', 'Both target notes /48'],
          ([label, sum(bool(r['selected']) for r in stress if r['correct'] == correct),
            sum(r['exact'] for r in stress if r['correct'] == correct)]
           for correct, label in ((True, 'Correct'), (False, 'Contradicted'))))
    lines += ['## Integer spelling sensitivity', '',
              'An extra check after observing lost citations for numbers. Score all four methods '
              'with the original leading-integer audit (for example, 18 metres and eighteen metres). '
              'The exploratory fallback only fills an empty Linked selection if the proposal begins '
              'with a number and exactly one visible sentence contains the complete span after '
              'folding simple integer spellings. No original references enter this decision. '
              'The first four joint columns and fallback joint use the integer audit. The last '
              'column uses strict text matching. Unsupported references use 12 questions, '
              'the other counts use 60.', '']
    table(lines, ['Run', 'Matching texts', 'Original joint', 'Literal joint', 'Linked joint',
                  'Second pass joint', 'Fallback joint', 'Fallback exact notes', 'Fallback unsupported', 'Fallback strict joint'],
          ([f"{d['model']} {METHODS[d['method']]}", d['answer'], *d['joint'].values(),
            d['fallback_joint'], d['fallback_exact'], d['fallback_unsupported'],
            d['fallback_strict']] for d in numeric))
    lines += ['[Inspect the additional selections](numeric.json), including those on nonmatching texts. '
              'This is a sensitivity analysis on known cases. The original scores above stand.', '']
    lines += ['## Run accounting', '',
              'Each model reuses 144 answers plus 44 deletion probes. '
              'Skip empty answers and normalized UNKNOWN. Identical second-pass prompts '
              'share one output within each model. '
              + ' '.join(f'{s} made {n} local calls.' for s, n in calls.items()), '']
    return '\n'.join(lines)


def build(folder, check=False):
    from posthoc_view import render

    rows, controls = replay(folder)
    stats = summarize(rows, controls)
    stress = alternatives()
    numeric = sensitivity(rows)
    calls = {s: len({r['prompt'] for r in rows + controls if r['model'] == s and 'prompt' in r})
             for s in run.INPUTS}

    def encode(obj):
        return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False) + '\n'

    files = {'metrics.json': encode(stats), 'observations.json': encode(rows),
             'controls.json': encode(controls), 'alternatives.json': encode(stress),
             'numeric.json': encode(numeric), 'REPORT.md': report(stats, stress, calls, numeric),
             'review.html': render(rows, stress)}
    for name, text in files.items():
        dest = folder / name
        if check:
            require(dest.read_bytes() == text.encode(), f'{name} is stale')
        else:
            dest.write_text(text)
    print(f'Checked {len(rows)} proposals, {len(controls)} deletions and {len(stress)} alternatives.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder, args.check)
