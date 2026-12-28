"""Score sentence selection and generation independently, with paired deltas on saved contexts."""
import argparse
import json
from collections import Counter
from pathlib import Path
from statistics import median

import audit
import benchmark
import dataio
import models
import passage_run as job
import passage_sensitivity as sensitivity
import reader
import report
from report import require


def check_key(docs, questions, key):
    require(set(key) == set(questions), 'Missing sentence labels')
    for i, case in questions.items():
        available = {s: text for _, _, s, text in job.candidates(docs, case['gold'])}
        ids = set(key[i])
        require(len(ids) == len(key[i]) and ids <= set(available), f'Invalid sentence for {i}')
        require({s.split('.')[0] for s in ids} == set(case['gold']), f'Incomplete key for {i}')
        require(not ids or any(case['answer'].casefold() in available[s].casefold() for s in ids),
                f'No answer span in key for {i}')


def read_rows(folder, mode, baseline, cases):
    log = json.loads((folder / f'{mode}.json').read_text())
    require(log['dataset'] == dataio.dataset_id() and log['frozen'] == job.PINS, 'Different inputs')
    require(log['model'] == list(models.REVISIONS['reader']) and log['tokens'] == 32 and
            log['temperature'] == log['seed'] == 0, 'Model or settings changed')
    require(log['program'] == job.digest(Path(job.__file__)), 'Runner changed')
    filtered = baseline
    fields = ['response']
    if mode == 'diagnostic':
        require(log['key'] == job.digest(folder / 'sentences.json'), 'Diagnostic label drift')
        filtered = [x for x in baseline if cases[x['case']]['gold'] and
                    set(cases[x['case']]['gold']) <= set(x['context'])]
    else:
        fields += ['extraction', 'direct']
    out = {}
    for r, expected in zip(log['rows'], filtered, strict=True):
        require(all(r[k] == expected[k] for k in ('case', 'method', 'context')), 'Context drift')
        for k in fields:
            require(isinstance(r[k]['raw'], str) and 0 < r[k]['ms'] < 1e6, 'Bad output')
        out[r['case'], r['method']] = r
    return out


def build_rows(folder):
    docs, questions, original = job.frozen()
    key = json.loads((folder / 'sentences.json').read_text())
    check_key(docs, questions, key)
    new = read_rows(folder, 'run', original, questions)
    diag = read_rows(folder, 'diagnostic', original, questions)
    post = json.loads((folder / 'sensitivity.json').read_text())
    require(post['source'] == job.digest(folder/'run.json') and
            post['program'] == job.digest(Path(sensitivity.__file__)), 'Parser run mismatch')
    corrected = {(r['case'],r['method']):r for r in post['rows']}
    require(len(corrected)==len(post['rows']), 'Repeated sensitivity case')
    scored = []
    for old in original:
        i, m, ctx = old['case'], old['method'], old['context']
        c, r = questions[i], new[i, m]
        entries = job.candidates(docs, ctx)
        selected, status = job.decode(r['extraction']['raw'], entries)
        require(selected == r['selected'] and status == r['status'], 'Selection drift')
        oracle = diag.get((i, m), {}).get('response', {}).get('raw')
        expected = set(key[i])
        present = set(selected)
        selection_docs = {x.split('.')[0] for x in present}
        record = dict(c, method=m, context=ctx, expected=key[i], selected=selected, status=status,
                      candidates=[dict(id=s, rank=rank, text=t, title=docs[ctx[rank-1]]['title'], letter=a)
                                  for a, rank, s, t in entries],
                      raw0=old['output'], replay=r['direct']['raw'], extract=r['extraction']['raw'],
                      raw1=r['response']['raw'], oracle=oracle, available=set(c['gold']) <= set(ctx),
                      complete=expected <= present if expected else None,
                      exact=expected == present and status in ('selected', 'unknown'),
                      cohort=audit.mismatch(c | {m: audit.prediction(c, old)}, m) or '',
                      direct_ms=r['direct']['ms'], extract_ms=r['extraction']['ms'],
                      generation_ms=r['response']['ms'])
        for suffix, output in [('0',old['output']), ('1',record['raw1']),
                               ('Replay',record['replay']), ('Oracle',oracle)]:
            if output is None:
                continue
            b = benchmark.generation(output, ctx, c)
            cites = reader.parse(output, ctx)[1]
            record['cited' + suffix] = sorted(cites)
            record['pass' + suffix] = bool(b.get('grounded', b.get('abstain')))
            record['text' + suffix] = bool(b['em']) if 'em' in b else None
            record['cite' + suffix] = bool(b['citations']) if 'citations' in b else None
        record['unseen'] = sorted(set(record['cited1']) - selection_docs)
        record['supported'] = bool(record['complete'] and record['pass1'] and not record['unseen'])
        fallback_ids = (sensitivity.recover(r['extraction']['raw'], entries)
                        if status == 'format' else selected)
        relaxed = record['raw1']
        if fallback_ids != selected:
            fixed = corrected.pop((i,m))
            require(fixed['context']==ctx and fallback_ids==fixed['selected'], 'Parser drift')
            relaxed = fixed['response']['raw']
        relaxed_score = benchmark.generation(relaxed, ctx, c)
        record.update(
            relaxed=relaxed, relaxed_ids=fallback_ids,
            relaxed_pass=bool(relaxed_score.get('grounded',relaxed_score.get('abstain'))),
            relaxed_complete=expected <= set(fallback_ids) if expected else None,
            valid_cite1=bool(record['cite1'] and not record['unseen']),
            valid_pass1=record['pass1'] and not record['unseen'])
        scored.append(record)
    require(not corrected, 'Unexpected sensitivity rows')
    return scored


def stats(group):
    answerable = [r for r in group if r['gold']]
    unknown = [r for r in group if not r['gold']]
    bridge = [r for r in answerable if r['kind'] == 'bridge']
    cohort = [r for r in answerable if r['cohort']]
    partial = [r for r in cohort if r['cohort'] == 'partial']
    full = [r for r in answerable if r['complete']]
    marginal = [r for r in answerable if r['available']]
    hits = sum(len(set(r['expected']) & set(r['selected'])) for r in answerable)
    n = sum(len(r['expected']) for r in answerable)
    selected = sum(len(r['selected']) for r in answerable)

    def count(rows, key):
        return sum(bool(r[key]) for r in rows)

    def metrics(rows, suffix):
        return {prefix: count(rows, prefix + suffix) for prefix in ('text','cite','pass')}

    def change(rows, key):
        from_old = [r for r in rows if r[key+'0']]
        return dict(before=len(from_old), after=count(rows, key+'1'),
                    gained=[r['id'] for r in rows if r[key+'1'] and not r[key+'0']],
                    lost=[r['id'] for r in from_old if not r[key+'1']],
                    paired=report.paired_interval({r['id']: int(r[key+'1']) - int(r[key+'0'])
                                                  for r in rows}))

    timing = {}
    for mode, times in [('direct', [r['direct_ms'] for r in group]),
                        ('staged', [r['extract_ms'] + r['generation_ms'] for r in group])]:
        timing[mode] = {'median_ms':round(median(times),1), 'p95_ms':round(benchmark.percentile(times,.95),1)}

    # Disjoint flow through the sentence and reader stages.
    flow = Counter()
    for r in answerable:
        bucket = ('retrieval_gap' if not r['available'] else
                  'selection_gap' if not r['complete'] else
                  'text_mismatch' if not r['text1'] else
                  'citation_mismatch' if not r['cite1'] else 'joint_pass')
        flow[bucket] += 1
    return dict(
        frozen_contexts=len(group), available=len(marginal),
        replay_changes=[r['id'] for r in group if r['raw0'] != r['replay']],
        replay=metrics(answerable, 'Replay'), replay_unknown=count(unknown,'passReplay'),
        comparison={k:change(answerable,k) for k in ('text','cite','pass')},
        unknown=dict(before=count(unknown,'pass0'),after=count(unknown,'pass1'),
                     extractor_unknown=count(unknown,'exact')),
        extraction=dict(status=dict(Counter(r['status'] for r in group)),
                        hits=hits, selected=selected, reference=n,
                        precision=round(hits/selected,5) if selected else None, recall=round(hits/n,5),
                        complete=len(full), exact=count(answerable,'exact'),
                        all_notes=sum(set(r['gold']) <= {s.split('.')[0] for s in r['selected']}
                                      for r in answerable)),
        given_complete=metrics(full, '1'), flow=dict(flow),
        selected_multiple=sum(len(r['selected'])>1 for r in group),
        shown_sources=count(answerable,'valid_cite1'), shown_joint=count(answerable,'valid_pass1'),
        sensitivity=dict(modified=sum(r['relaxed_ids']!=r['selected'] for r in group),
                         complete=count(answerable,'relaxed_complete'),
                         joint=count(answerable,'relaxed_pass'),
                         unknown=count(unknown,'relaxed_pass'),
                         partial=count(partial,'relaxed_pass')),
        unseen_citations=[r['id'] for r in group if r['unseen']],
        supported=count(answerable,'supported'),
        bridge=dict(available=count(bridge,'available'), complete=count(bridge,'complete'),
                    before=metrics(bridge,'0'), after=metrics(bridge,'1'),
                    cited_both=sum(set(r['gold']) <= set(r['cited1']) for r in bridge),
                    diagnostic=metrics([r for r in bridge if r['available']],'Oracle')),
        cohort=dict(total=len(cohort), complete=count(cohort,'complete'), after=metrics(cohort,'1')),
        partial=dict(ids=[r['id'] for r in partial], complete=count(partial,'complete'),
                     after=metrics(partial,'1'), diagnostic=metrics(partial,'Oracle')),
        same_subset=dict(n=len(marginal),direct=metrics(marginal,'0'),
                         staged=metrics(marginal,'1'),diagnostic=metrics(marginal,'Oracle')),
        timing=timing)


def describe(rows, metrics):
    lines = [
        '# What changes when the reader selects its evidence first?', '',
        'Paired offline follow-up on the original 72 synthetic questions. Each of the 144 contexts '
        'preserves all five original note IDs, their order and their contents. '
        'Both arms use the pinned 4-bit Qwen2.5 1.5B Instruct. The intervention adds a separate '
        'sentence selector. The final reader gets only selected sentences, note titles and original ranks.', '',
        '## Paired results', '',
        'Results use the original normalized text and exact note-set scorer. Twelve unanswerable '
        'questions are scored separately. Each cell shows direct → two-stage under one retriever.', '',
        '| Search | Text /60 | Sources /60 | Both /60 | Correct abstentions /12 | Median reader time, ms |',
        '|---|---:|---:|---:|---:|---:|']
    for method, s in metrics.items():
        cells = [f"{c['before']} → {c['after']}" for c in [*s['comparison'].values(), s['unknown']]]
        t = s['timing']
        lines.append('| ' + ' | '.join([method, *cells, f"{t['direct']['median_ms']} → {t['staged']['median_ms']}"])+' |')
    for method, s in metrics.items():
        joint = s['comparison']['pass']
        d, lo, hi = joint['paired']
        lines += ['', f"**{method}.** {len(joint['gained'])} new passes and {len(joint['lost'])} "
                  f"regressions. Paired change {d*100:+.1f} percentage points "
                  f"(95% project bootstrap interval {lo*100:+.1f} to {hi*100:+.1f}). "
                  f"The direct replay reproduced {72-len(s['replay_changes'])}/72 raw responses. "
                  f"Citations to unshown notes occurred in {len(s['unseen_citations'])} staged responses. "
                  f"{s['supported']}/60 passed both the legacy test and full sentence coverage."]
    lines += ['', '## Sentence extraction', '',
              'One independently prepared, AI-assisted reference set per question. A sentence is a verbatim '
              'span from a note body. The note title is retained as context. Eight single-note items require '
              'two sentences to preserve context, including b01 and b19 where a shorter reading is plausible. '
              'Coverage allows extra sentences. Exact match does not. Counts exclude the abstention items.', '',
              '| Search | Full context | All required sentences | Exact sentence set | Hits / selected | Hits / 80 required | Joint passes given full extraction |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for m, s in metrics.items():
        e = s['extraction']
        lines.append(f"| {m} | {s['available']}/60 | {e['complete']}/60 | {e['exact']}/60 | "
                     f"{e['hits']}/{e['selected']} | {e['hits']}/80 | {s['given_complete']['pass']}/{e['complete']} |")
    lines += ['', '## Where does the chain break?', '',
              'Assign one first mismatch to each answerable case. Failure to include a labeled sentence '
              'does not establish that no other passage could suffice. A wrong strict answer may be a formatting difference.', '',
              '| Search | Retrieval gap | Extraction gap despite complete context | Text mismatch after coverage | Correct text, wrong source set after coverage | All pass |',
              '|---|---:|---:|---:|---:|---:|']
    for m, s in metrics.items():
        counts = [str(s['flow'].get(k,0)) for k in ('retrieval_gap','selection_gap','text_mismatch',
                                                      'citation_mismatch','joint_pass')]
        lines.append('| ' + ' | '.join([m,*counts]) + ' |')
    lines += ['', '## Label-assisted diagnostic', '',
              'Only answerable questions with all required notes in the fixed top five qualify. The control supplies '
              'the reference sentences to the same reader. It uses labels, is not a deployable result '
              'and does not guarantee optimal generation.', '',
              '| Search | Eligible | Direct both | Staged both | Reference text | Reference sources | Reference both |',
              '|---|---:|---:|---:|---:|---:|---:|']
    for m, s in metrics.items():
        f = s['same_subset']
        d = f['diagnostic']
        lines.append(f"| {m} | {f['n']} | {f['direct']['pass']} | {f['staged']['pass']} | "
                     f"{d['text']} | {d['cite']} | {d['pass']} |")
    lines += ['', '## Format sensitivity and unseen citations', '',
              'The preselected strict parser accepts bracketed letters or UNKNOWN. No valid strict output '
              'selected more than one sentence. After inspecting raw outputs, a second parser kept recognized '
              'bracketed letters even when accompanied by prose and accepted one bare capital letter. '
              'Only changed selections required another reader call. This is an exploratory check. '
              'The primary scores above retain all original failures.', '',
              '| Search | Reparsed /72 | Full extraction /60 | Joint /60 | Clean abstention /12 |',
              '|---|---:|---:|---:|---:|']
    for m,s in metrics.items():
        u=s['sensitivity']
        lines.append(f"| {m} | {u['modified']} | {u['complete']} | {u['joint']} | {u['unknown']} |")
    lines += ['', 'The original scorer maps any cited index to the corresponding note in the original '
              'top five. A rank can accidentally be correct even if the staged reader never saw that note. '
              'Requiring all cited notes to be shown gives these strict two-stage scores.', '']
    for m,s in metrics.items():
        lines.append(f"- {m} has {s['shown_sources']}/60 exact sets of visible notes "
                     f"and {s['shown_joint']}/60 exact answers with matching visible notes.")
    lines += ['', '## Original ten hybrid cases with a text match and a citation error', '',
              'Four originally cited one of two notes. The raw responses use the original one-based ranks. '
              'A dot in a sentence ID separates the note ID and one-based sentence index.', '',
              '| Case | Citation error | Required sentences | Selected sentences | Direct | Staged | With labeled passages |',
              '|---|---|---|---|---|---|---|']
    for r in rows:
        if r['method'] == 'graph_fusion' and r['cohort']:
            cells = [r['id'],r['cohort'], ', '.join(r['expected']),', '.join(r['selected']) or '—',
                     *[report.cell(r[k]) for k in ('raw0','raw1','oracle')]]
            lines.append('| ' + ' | '.join(cells) + ' |')
    lines += ['', '## How to read these results', '',
              '- Original text normalization ignores case and punctuation. Number words and digits still differ. '
              'A citation is a note ID resolved from its rank. The scorer never fills in missing citations.',
              '- The selector returns bracketed letters mapped to sentences. Invalid output is logged '
              'and supplies no notes. The second call still runs. Selected passages stay in the original order.',
              '- The first 12 saved rows of a preliminary, interrupted run omitted titles. Those rows '
              'were excluded and the experiment restarted from the first question with titles throughout.',
              '- Selection and final generation share a greedy model but have separate prompts. '
              'The diagnostic uses the same final prompt. No reader sees expected answer strings as labels.',
              '- Comparisons use the original direct logs. The fresh replay checks drift and supplies the '
              'direct timing. Reader time includes prompt formatting and generation, excluding retrieval and model loading.',
              '- The paired interval uses 5,000 resamples of the 12 six-question projects, seed 71. '
              'The two retrieval conditions share questions. No independent test set or human adjudication was used.',
              '', '[Raw runs](run.json) · [Reparse run](sensitivity.json) · [Reference sentences](sentences.json) · [Diagnostic](diagnostic.json) · '
              '[Summary and changed case IDs](metrics.json) · [Direct answers](../answers.json)', '']
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--folder', type=Path, default=job.FOLDER)
    parser.add_argument('--rows', type=Path, help='Optional detailed JSON for offline review')
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    rows = build_rows(args.folder)
    metrics = {m: stats([r for r in rows if r['method']==m]) for m in job.METHODS}
    artifacts = {'metrics.json':json.dumps(metrics,ensure_ascii=False,indent=2,allow_nan=False)+'\n',
                 'REPORT.md':describe(rows, metrics)}
    for name, text in artifacts.items():
        dest = args.folder / name
        if args.check:
            require(dest.read_text()==text, f'Stale {name}')
        else:
            dest.write_text(text)
    if args.rows:
        dataio.dump(args.rows, rows)
    print(f"Verified {len(rows)} frozen pairs with {sum(r['oracle'] is not None for r in rows)} diagnostics.")


if __name__ == '__main__':
    main()
