"""Trace sentence citations back to the exact visible body, then compare with the labels."""
import argparse
import json
from pathlib import Path

import citation_run
import citation_score
import passage_run as frozen
import passage_score
import pointer_run as run
import reader
from benchmark import normalize
from report import cell, paired_interval, require

NAMES = {'bm25': 'BM25', 'graph_fusion': 'Hybrid', 'direct': 'Direct', 'sentences': 'Sentence IDs',
         'relabel': 'Relabeled IDs', 'swap': 'Swapped examples'}


def resolve(raw, context, sentences, lookup):
    """Resolve only printed numbers. No query, answer key, fallback or fuzzy matching."""
    text, refs = reader.parse(raw, lookup or context)
    bad = 'INVALID' in refs
    selected = sorted(refs - {'INVALID'}) if lookup else []
    cited = {sid.split('.')[0] for sid in selected} if lookup else set(refs)
    if bad:
        cited.add('INVALID')
    quotes = [dict(id=sid, note=sid.split('.')[0], number=lookup.index(sid)+1,
                   body=sentences[sid]) for sid in selected]
    # Exploratory audit on the literal exported quotes, without labels or parent text.
    bodies = {q['id']: dict(body=q['body']) for q in quotes}
    numeric = citation_score.number_check(text, selected, bodies)
    return dict(raw=raw, text=text, cited=sorted(cited), selected=selected, lookup=lookup,
                quotes=quotes, number_found=numeric, status='invalid_id' if bad else 'ok')


def grade(result, case, key):
    expected = set(case['gold'])
    cited = set(result['cited'])
    chosen = set(result['selected'])
    exact = expected == cited
    match = normalize(result['text']) == normalize(case['answer'])
    pointers = bool(result['lookup'] and expected)
    exact_ids = pointers and chosen == set(key) and result['status'] == 'ok'
    return result | dict(
        em=match if expected else None, citation_complete=expected <= cited if expected else None,
        citations=exact if expected else None, grounded=exact and match if expected else None,
        abstain=match and not cited if not expected else None, quoted_pass=None,
        complete_sentences=set(key) <= chosen if pointers else None,
        exact_sentences=exact_ids if pointers else None,
        sentence_joint=exact_ids and match if pointers else None)


def validate(log, size, plan, probe=False):
    require({k: v for k, v in log.items() if k != 'rows'} == run.metadata(size, probe), 'Run settings differ')
    for row, (spec, _) in zip(log['rows'], plan, strict=True):
        require(isinstance(row.get('raw'), str) and row == spec | dict(raw=row['raw']),
                f"Unexpected input, mapping or output at {spec['id']} / {spec['condition']}")


def previous():
    """Bring in the strict historical comparisons, leaving the underlying logs unchanged."""
    _, traces, _ = citation_score.replay(citation_run.OUT)
    history = {}
    for r in traces:
        if r['model'] not in citation_run.FAMILIES or r['scope'] != 'full':
            continue
        if r['condition'] not in citation_run.LIMITS:
            continue
        item = {k: r.get(k) for k in ('raw', 'text', 'cited', 'em', 'citations', 'grounded',
                                      'abstain', 'quoted_pass', 'status')}
        item.update(selected=[], lookup=[], exact_sentences=None)
        history.setdefault((r['id'], r['method'], r['model']), {})[r['condition']] = item
    for r in passage_score.build_rows(frozen.FOLDER):
        s = r['scores']['strict']
        selection = dict(raw=r['raw1'], text=reader.parse(r['raw1'], r['context'])[0],
                         selected=r['selected'], cited=s['cited'], status=r['status'],
                         em=s['text'], citations=s['exact'], lookup=[], quoted_pass=None,
                         grounded=s['passed'] if r['gold'] else None,
                         abstain=s['passed'] if not r['gold'] else None,
                         exact_sentences=r['exact'] if r['gold'] else None)
        for size in citation_run.FAMILIES:
            history[r['id'], r['method'], size]['selection'] = selection
    return history


def replay(folder):
    docs, questions, saved = frozen.frozen()
    key = json.loads((frozen.FOLDER / 'sentences.json').read_text())
    passage_score.check_key(docs, questions, key)
    plan = list(run.jobs())
    history = previous()
    rows = []
    for size in citation_run.FAMILIES:
        log = json.loads((folder / run.filename(size)).read_text())
        validate(log, size, plan)
        outputs = {(r['id'], r['method'], r['condition']): r for r in log['rows']}
        for item in saved:
            i, m, ctx = item['case'], item['method'], item['context']
            sentences = {sid: body for sid, (_, body) in run.sentences(docs, ctx).items()}
            arms = {}
            for arm in run.ARMS:
                spec = outputs[i, m, arm]
                result = resolve(spec['raw'], ctx, sentences, spec['lookup'])
                arms[arm] = grade(result, questions[i], key[i])
            rows.append(questions[i] | dict(method=m, model=size, context=ctx, sentences=sentences,
                        key=key[i], arms=arms, previous=history[i, m, size]))
    add_probe(folder, rows)
    return dict(notes=docs, rows=rows)


def add_probe(folder, rows):
    index = {(r['model'], r['method'], r['id']): r for r in rows}
    plan = list(run.probe_jobs())
    for model in citation_run.FAMILIES:
        probe = json.loads((folder / run.filename(model, True)).read_text())
        validate(probe, model, plan, probe=True)
        for item in probe['rows']:
            row = index[model, item['method'], item['id']]
            require(not row['gold'], 'Unexpected probe question')
            extra = row.setdefault('probe', dict(variants=[]))
            raw = item['raw']
            text, cited = reader.parse(raw, row['context'])
            if item['condition'] == 'factorial':
                extra['variants'].append(dict(first=item['first'], second=item['second'], raw=raw,
                                              match=normalize(text) == normalize(item['second'])))
            else:
                extra.update(no_examples=raw, abstain=normalize(text) == 'unknown' and not cited)


def probe_summary(rows):
    controls = [r for r in rows if 'probe' in r]
    require(len(controls) == 12, 'Missing refusal control')
    focus = next(r for r in controls if r['id'] == 'c24')
    variants = focus['probe']['variants']
    require(len(variants) == 8, 'Missing c24 combinations')
    gains, losses = [], []
    for r in controls:
        before, after = r['arms']['direct']['abstain'], r['probe']['abstain']
        if after != before:
            (gains if after else losses).append(r['id'])
    return dict(variants=variants, no_examples=sum(r['probe']['abstain'] for r in controls),
                c24_no_examples=focus['probe']['no_examples'], gains=gains, losses=losses,
                direct_repeat=variants[0]['raw'] == focus['arms']['direct']['raw'],
                swap_repeat=variants[-1]['raw'] == focus['arms']['swap']['raw'])


def counts(rows, arm):
    ans = [r['arms'][arm] for r in rows if r['gold']]
    unknown = [r['arms'][arm] for r in rows if not r['gold']]
    metrics = ['em', 'citation_complete', 'citations', 'grounded']
    if arm in run.POINTERS:
        metrics += ['complete_sentences', 'exact_sentences', 'sentence_joint']

    def tally(group):
        return dict(n=len(group), **{k: sum(r[k] for r in group) for k in metrics})

    return dict(
        all=tally(ans),
        single=tally([r['arms'][arm] for r in rows if len(r['gold']) == 1]),
        bridge=tally([r['arms'][arm] for r in rows if len(r['gold']) == 2]),
        unanswerable=len(unknown), abstain=sum(a['abstain'] for a in unknown),
        invalid=sum(a['status'] == 'invalid_id' for a in ans + unknown),
        no_cite=sum(not a['cited'] for a in ans),
        number_checked=sum(r['arms'][arm]['number_found'] is not None for r in rows),
        number_missing=[r['id'] for r in rows if r['arms'][arm]['number_found'] is False])


def paired(rows):
    changes = {r['id']: int(r['arms']['sentences']['grounded']) - int(r['arms']['direct']['grounded'])
               for r in rows if r['gold']}
    return dict(gains=[i for i, d in changes.items() if d > 0],
                losses=[i for i, d in changes.items() if d < 0], interval=paired_interval(changes))


def stability(rows):
    """Only count a repeated nonempty set if all its IDs were valid in both arms."""
    checks = dict(either=[], both=[], same=[], same_numbers_different_sentences=[], both_empty=[],
                  text_changed=[], invalid=[])
    for r in rows:
        if not r['gold']:
            continue
        i = r['id']
        left, right = (r['arms'][k] for k in run.POINTERS)
        a, b = left['selected'], right['selected']
        if normalize(left['text']) != normalize(right['text']):
            checks['text_changed'].append(i)
        if a or b:
            checks['either'].append(i)
        if any(s['status'] != 'ok' for s in (left, right)):
            checks['invalid'].append(i)
        elif not a and not b:
            checks['both_empty'].append(i)
        elif a and b:
            checks['both'].append(i)
            if a == b:
                checks['same'].append(i)
            elif {x['number'] for x in left['quotes']} == {x['number'] for x in right['quotes']}:
                checks['same_numbers_different_sentences'].append(i)
    return checks


def examples(rows, docs):
    """Look for both the original and replacement phrases in both conditions."""
    checks = {k: [] for k in ('old_direct', 'new_direct', 'old_swap', 'new_swap',
                              'tracked', 'text_changed', 'citations_changed')}
    mapping = {normalize(a): normalize(b) for a, b in run.EXAMPLES}
    for r in rows:
        i = r['id']
        a, b = (r['arms'][k] for k in ('direct', 'swap'))
        x, y = normalize(a['text']), normalize(b['text'])
        visible = [' ' + normalize(docs[n][field]) + ' ' for n in r['context'] for field in ('title', 'body')]
        for tag, value in [('direct', x), ('swap', y)]:
            if any(' ' + value + ' ' in body for body in visible):
                continue
            if value in mapping:
                checks['old_' + tag].append(i)
            if value in mapping.values():
                checks['new_' + tag].append(i)
        if i in checks['old_direct'] and i in checks['new_swap'] and mapping[x] == y:
            checks['tracked'].append(i)
        if x != y:
            checks['text_changed'].append(i)
        if a['cited'] != b['cited']:
            checks['citations_changed'].append(i)
    return checks


def summarize(payload):
    result = []
    for model in citation_run.FAMILIES:
        for method in frozen.METHODS:
            group = [r for r in payload['rows'] if r['model'] == model and r['method'] == method]
            bridges = [r for r in group if r['kind'] == 'bridge']
            require(len({r['id'] for r in group}) == len(group) == 72 and len(bridges) == 12, 'Bad group')
            result.append(dict(method=method, model=model, metrics={a: counts(group, a) for a in run.ARMS},
                               primary=paired(bridges), all_paired=paired(group), stability=stability(group),
                               examples=examples(group, payload['notes']), probe=probe_summary(group),
                               replay_changes=[r['id'] for r in group
                                               if r['arms']['direct']['raw'] != r['previous']['direct']['raw']]))
    return result


def evidence(rows):
    """A usable answer and exact quotes, with no reference labels or historical outputs."""
    return [dict(id=r['id'], method=r['method'], model=r['model'], condition=arm,
                 **{k: r['arms'][arm][k] for k in ('text', 'status', 'quotes')})
            for r in rows for arm in run.POINTERS]


def render(groups, rows):
    lines = ['# What survives when citation numbers change?', '',
             '[Protocol and findings](../../EXPERIMENT-4.md) · [Offline comparison](review.html) · '
             '[Metrics and case IDs](metrics.json) · [Resolved quotes](evidence.json) · '
             '[1.5B traces](1.5B.json) · [3B traces](3B.json)', '',
             'Each run has 72 questions. The five notes and their order stay fixed within each method. '
             'The two search methods use the same questions. Treat each row as a separate comparison.', '',
             '## Primary comparison on 12 two-source questions', '',
             'A joint pass requires a normalized answer match and exactly the required note set. '
             'Sentence IDs are resolved to their parent notes for the comparison. The stricter last column '
             'requires the right answer and exactly the reference sentences. All 12 questions count, '
             'including the one where retrieval missed a note.', '']
    primary, all_cases, details, stability_rows, swap_rows, replay_rows = [], [], [], [], [], []
    for group in groups:
        tag = [NAMES[group['method']], group['model']]
        metrics = group['metrics']
        d = group['primary']
        a = metrics['direct']['bridge']
        b = metrics['sentences']['bridge']
        change, lo, hi = [v * 100 for v in d['interval']]
        primary.append([*tag, a['grounded'], b['em'], b['citation_complete'], b['grounded'],
                        len(d['gains']), len(d['losses']),
                        f'{change:+.1f} ({lo:+.1f} to {hi:+.1f})', b['sentence_joint']])
        for arm, v in metrics.items():
            overall = v['all']
            all_cases.append([*tag, NAMES[arm], overall['em'], overall['citation_complete'],
                              overall['citations'], overall['grounded'], v['single']['grounded'],
                              v['bridge']['grounded'], v['abstain'], v['no_cite'], v['invalid']])
            if arm in run.POINTERS:
                bridge = v['bridge']
                details.append([*tag, NAMES[arm], overall['complete_sentences'], overall['exact_sentences'],
                                overall['grounded'], overall['sentence_joint'], bridge['complete_sentences'],
                                bridge['sentence_joint']])
        h = group['stability']
        stability_rows.append([*tag, *[len(h[k]) for k in ('both', 'same', 'same_numbers_different_sentences',
                                                          'both_empty', 'invalid', 'text_changed')]])
        x = group['examples']
        swap_rows.append([*tag, *[len(x[k]) for k in ('old_direct', 'new_direct', 'old_swap', 'new_swap')],
                          ', '.join(x['tracked']) or '—', len(x['text_changed']), len(x['citations_changed'])])
        replay_rows.append([*tag, 72-len(group['replay_changes']), ', '.join(group['replay_changes']) or '—'])
    table = citation_score.table
    lines += table(['Search', 'Size', 'Direct joint', 'IDs text', 'IDs both cited', 'IDs joint', 'Gains', 'Losses',
                    'Change in pp (95% interval)', 'Exact sentences + text'], primary)
    lines += ['The difference is Sentence IDs minus Direct. Intervals use 5,000 paired project resamples '
              'with seed 71. With 12 projects, a zero-width interval can simply mean no observed changes.', '',
              '## All questions', '',
              'All cited allows extras. Exact notes rejects extra or invalid numbers. '
              'The two joint slices partition 60 answerable questions. Missing citations count answers '
              'with no bracketed rank among those 60. Abstention requires UNKNOWN without citations.', '']
    lines += table(['Search', 'Size', 'Prompt', 'Text /60', 'All cited /60', 'Exact notes /60',
                    'Joint /60', 'Joint /48 single', 'Joint /12 two notes', 'Abstain /12',
                    'No citation /60', 'Invalid ID /72'], all_cases)
    lines += ['## Does a correct note point to the right sentence?', '',
              'The lookup copies literal body text from the five visible notes. Complete coverage permits '
              'extra sentences. Exact sentences requires equality with the reference set and valid IDs. '
              'A correct parent note can still contain a different fact. The reference set is one annotation.', '']
    lines += table(['Search', 'Size', 'Prompt', 'Coverage /60', 'Exact sentences /60', 'Note joint /60',
                    'Sentence joint /60', 'Coverage /12 two notes', 'Sentence joint /12 two notes'], details)
    lines += ['## Exploratory numeric check on copied sentences', '',
              'After seeing a mismatch on b23, apply the same lexical integer check as in Experiment 3 '
              'to every answer containing a simple integer with at least one resolved sentence. '
              'Include unanswerable questions. Check whether the complete answer token sequence '
              'occurs in any selected sentence, allowing the limited number-word dictionary. '
              'A flag can reflect wording or units. A match cannot establish that the number answers '
              'the question. These flags do not change any scores.', '']
    numbers = []
    for g in groups:
        for arm in run.POINTERS:
            values = g['metrics'][arm]
            missing = values['number_missing']
            numbers.append([NAMES[g['method']], g['model'], NAMES[arm], values['number_checked'],
                            len(missing), ', '.join(missing) or '—'])
    lines += table(['Search', 'Size', 'Prompt', 'Checked /72', 'Flagged', 'Flagged IDs'], numbers)
    lines += ['## Relabeling control', '',
              'Relabeling changes every sentence number while preserving sentence order. The first column '
              'counts questions with valid, nonempty selections in both runs. The next two are subsets of '
              'that column. Empty agreement earns no credit. Invalid means at least one invalid rank in '
              'either response. All counts refer to the 60 answerable questions.', '']
    lines += table(['Search', 'Size', 'Both nonempty and valid', 'Same sentence set',
                    'Same numbers, different sentences', 'Both empty', 'Invalid', 'Text changed'], stability_rows)
    lines += ['## Example swap', '',
              'Direct uses cobalt blue and 12 metres. The swap uses ivory prism and 47 litres. '
              'Count an exact normalized answer only when the phrase is absent from all five titles and bodies. '
              'Tracked IDs switch from an old example to its paired replacement. The last two columns count '
              'any change in normalized text or the cited note set across all 72 cases. '
              'Changes can extend beyond literal copying.', '']
    lines += table(['Search', 'Size', 'Old in direct', 'New in direct', 'Old in swap', 'New in swap',
                    'Tracked IDs', 'Text changed', 'Citations changed'], swap_rows)
    lines += ['### Inspect the paired responses', '',
              'Unanswerable c24 asks for the length of a shipping route depicted on a textile. '
              'The notes give no length. b17 asks where the harbor rotation records outstanding incidents. '
              'Its answer requires two notes. These examples were identified before the new runs finished.', '']
    examples = []
    for r in rows:
        if r['id'] not in ('c24', 'b17'):
            continue
        examples.append([r['id'], NAMES[r['method']], r['model'],
                         *[cell(r['arms'][a]['raw']) or '—' for a in ('direct', 'swap', 'sentences', 'relabel')]])
    lines += table(['Case', 'Search', 'Size', 'Direct', 'Swapped examples', 'Sentence IDs', 'Relabeled IDs'], examples)
    lines += ['## Exploratory probe after inspecting 1.5B', '',
              'Hold c24 and all five notes fixed. Cross the two first examples, two numbers and '
              'two units. These eight responses per method and model concern one question. '
              'The columns show raw answers, including the ranks copied or selected by the reader. '
              'The original and fully swapped prompts are repeated controls.', '',
              '[1.5B probe](1.5B-probe.json) · [3B probe](3B-probe.json)', '']
    variants = [g['probe']['variants'] for g in groups]
    columns = [NAMES[g['method']] + ' ' + g['model'] for g in groups]
    lines += table(['First example', 'Second example', *columns], [
        [batch[0]['first'], batch[0]['second'], *(cell(item['raw']) or '—' for item in batch)]
        for batch in zip(*variants, strict=True)])
    lines += ['### Remove examples on the 12 unanswerable cases', '',
              'The instruction to abstain is unchanged. Count UNKNOWN with no citations. '
              'This subset cannot measure lost correct answers on answerable questions. '
              'The last two columns report verbatim repeatability for the two c24 controls above.', '']
    controls = []
    for g in groups:
        extra = g['probe']
        controls.append([NAMES[g['method']], g['model'], g['metrics']['direct']['abstain'],
                         extra['no_examples'], ', '.join(extra['gains']) or '—',
                         ', '.join(extra['losses']) or '—', cell(extra['c24_no_examples']) or '—',
                         'yes' if extra['direct_repeat'] else 'no', 'yes' if extra['swap_repeat'] else 'no'])
    lines += table(['Search', 'Model', 'Direct', 'Without examples', 'Gains', 'Losses',
                    'c24 without examples', 'Direct repeats', 'Swap repeats'], controls)
    lines += ['## Direct answers reproduced from Experiment 3', '',
              'Compare raw text including whitespace. The new batch contains all four variants together. '
              'The primary comparison always uses this fresh direct run.', '']
    lines += table(['Search', 'Size', 'Identical /72', 'Changed questions'], replay_rows)
    lines += ['The [viewer](review.html) also includes the strict 1.5B selection result from '
              '[Experiment 2](../extraction/REPORT.md) and the two strict JSON prompts from '
              '[Experiment 3](../citations/REPORT.md). No diagnostic inputs or repaired answers are used here.', '']
    return '\n'.join(lines)


def build(folder, check=False):
    import pointer_view

    payload = replay(folder)
    rows = payload['rows']
    groups = summarize(payload)
    files = {'REPORT.md': render(groups, rows), 'review.html': pointer_view.render(payload)}
    for name, data in [('metrics.json', groups), ('evidence.json', evidence(rows))]:
        files[name] = json.dumps(data, indent=2, ensure_ascii=False, allow_nan=False) + '\n'
    for name, data in files.items():
        path = folder / name
        if check:
            require(path.is_file() and path.read_bytes() == data.encode(), f'Stale {name}')
        else:
            path.write_bytes(data.encode())
    print(f'Verified {len(rows)} paired groups with {len(run.ARMS)} prompts each.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder, args.check)
