"""Offline replay of citation controls and structured answers on frozen evidence."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import citation_run as run
import citation_view
import passage_run as frozen
import reader
from benchmark import normalize
from report import INTEGER_WORDS, paired_interval, require

# Manually checked against the two labeled passages. Never passed to a reader.
# Each pair is (the note identifying the link, the note supplying the final fact).
ROLES = {
    'a05': ('A01', 'A02'), 'a11': ('A06', 'A07'), 'a17': ('A11', 'A12'), 'a23': ('A16', 'A17'),
    'b05': ('B02', 'B04'), 'b11': ('B07', 'B09'), 'b17': ('B12', 'B14'), 'b23': ('B17', 'B19'),
    'c05': ('C01', 'C02'), 'c11': ('C06', 'C07'), 'c17': ('C11', 'C12'), 'c23': ('C16', 'C17'),
}
RULES = ('rank1', 'fill_first', 'fill_span')
SAVED = '1.5B saved'
UNWRAP = {'unwrap_set': 'json_set', 'unwrap_steps': 'json_steps'}
LABELS = {'bm25': 'BM25', 'graph_fusion': 'Hybrid', 'direct': 'Direct', 'ordered': 'Link first',
          'rank1': 'Replace with [1]',
          'fill_first': 'Fill with [1]', 'fill_span': 'Fill by span',
          'json_set': 'JSON list', 'json_steps': 'JSON steps',
          'unwrap_set': 'List (unwrapped)', 'unwrap_steps': 'Steps (unwrapped)'}


def control(rule, raw, context, docs):
    """No labels, question type, sentence key or reference answers enter this function."""
    answer, cited = reader.parse(raw, context)
    words = normalize(answer)
    if not words or words == 'unknown' or (rule != 'rank1' and cited):
        return raw
    if rule in ('rank1', 'fill_first'):
        return answer + ' [1]'
    require(rule == 'fill_span', 'Unknown control')
    for rank, note in enumerate(context, 1):
        if f' {words} ' in ' ' + normalize(docs[note]['body']) + ' ':
            return f'{answer} [{rank}]'
    return raw


def unique_object(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'Duplicate JSON field')
    return obj


def structured(raw, mode):
    """Strict JSON with integer ranks. Never salvage a malformed model response."""
    # Exploratory sensitivity only. Never extract substrings from prose or coerce IDs.
    if mode in UNWRAP:
        fence = re.fullmatch(r'```(?:json)?[ \t]*\r?\n(.+?)\r?\n```', raw.strip(), re.S | re.I)
        if fence:
            raw = fence[1]
    obj = json.loads(raw, object_pairs_hook=unique_object)
    if mode in UNWRAP and type(obj) is list and len(obj) == 1:
        obj = obj[0]
    mode = UNWRAP.get(mode, mode)
    field = 'steps' if mode == 'json_steps' else 'sources'
    require(isinstance(obj, dict) and set(obj) == {'answer', field}, 'Unexpected fields')
    text = obj['answer']
    require(isinstance(text, str) and normalize(text) and not re.search(r'\[\d+\]', text),
            'Invalid answer field')
    require(isinstance(obj[field], list), 'Expected an array')
    ranks, quotes = [], []
    for value in obj[field]:
        if field == 'steps':
            require(isinstance(value, dict) and set(value) == {'source', 'claim'}, 'Invalid step')
            quote = value['claim']
            require(isinstance(quote, str) and normalize(quote), 'Missing claim')
            quotes.append(quote)
            value = value['source']
        require(type(value) is int, 'Expected an integer source ID')
        ranks.append(value)
    return text.strip(), ranks, quotes


def span(quote, body):
    """Case-sensitive, contiguous verbatim span apart from whitespace, with word boundaries."""
    value = ' '.join(quote.split())
    return bool(value and re.search(r'(?<!\w)' + re.escape(value) + r'(?!\w)', ' '.join(body.split())))


def evaluate(case, context, visible, mode, raw, bodies, references):
    """Keep text, completeness, exact set and valid quote attribution distinct."""
    status = 'ok'
    reason = None
    steps = []
    if mode in ('json_set', 'json_steps') or mode in UNWRAP:
        try:
            text, ranks, quotes = structured(raw, mode)
        except (ValueError, RecursionError) as exc:
            reason = ('Unreadable JSON' if isinstance(exc, (json.JSONDecodeError, RecursionError))
                      else str(exc))
            text, ranks, quotes, status = '', [], [], 'format'
        cited = {context[n-1] if 1 <= n <= len(context) else 'INVALID' for n in ranks}
        for n, quote in zip(ranks, quotes):
            note = context[n-1] if 1 <= n <= len(context) else 'INVALID'
            steps.append(dict(note=note, claim=quote,
                              in_note=n in visible and span(quote, bodies[note]),
                              in_key=n in visible and any(span(quote, s) for s in references.get(note, []))))
    else:
        text, cited = reader.parse(raw, context)
    shown = {context[n-1] for n in visible}
    if cited - shown:
        status = 'invalid_id'
    gold = set(case['gold'])
    match = normalize(text) == normalize(case['answer'])
    exact = status == 'ok' and cited == gold
    complete = gold <= (cited & shown)
    result = dict(raw=raw, text=text, cited=sorted(cited), status=status, steps=steps,
                  em=match if gold else None, citation_complete=complete if gold else None,
                  citations=exact if gold else None, grounded=match and exact if gold else None,
                  abstain=match and exact if not gold else None)
    if reason:
        result['format_reason'] = reason
    if mode in ('direct', 'ordered') and len(gold) == 2:
        roles = ROLES[case['id']]
        require(set(roles) == gold, 'Incorrect link and fact labels')
        ranks = [int(x) for x in re.findall(r'\[(\d+)\]', raw)]
        result['role_order'] = exact and tuple(context[n-1] for n in ranks) == roles
    if mode in ('json_steps', 'unwrap_steps') and gold:
        result['quoted_pass'] = match and exact and all(s['in_note'] for s in steps)
        result['key_pass'] = result['quoted_pass'] and all(s['in_key'] for s in steps)
        # A short quote can match one sentence without covering all required sentences.
        # Conversely, a multi-sentence quote can copy the whole key across a boundary.
        # The coverage check allows extra text, including a note heading.
        result['coverage_pass'] = match and exact and all(
            references.get(note) and all(
                any(s['note'] == note and span(sentence, s['claim']) for s in steps)
                for sentence in references[note])
            for note in gold)
        result['copied_pass'] = result['quoted_pass'] and result['coverage_pass']
    return result


def validate(log, size, plan, ordered=False):
    require({k: v for k, v in log.items() if k != 'rows'} == run.metadata(size, ordered), 'Run settings changed')
    for row, (expected, _) in zip(log['rows'], plan, strict=True):
        require(isinstance(row.get('raw'), str) and row == expected | {'raw': row['raw']},
                f"Wrong prompt, context or row at {expected['id']}")


def replay(folder):
    docs, questions, saved = frozen.frozen()
    key = json.loads((frozen.FOLDER / 'sentences.json').read_text())
    plan = list(run.jobs())
    ordered_plan = list(run.ordered_jobs())
    rows = []
    replay_changes = {m: [] for m in frozen.METHODS}
    old = {(r['case'], r['method']): r['output'] for r in saved}

    def add(size, spec, raw):
        i, method, ctx = spec['id'], spec['method'], spec['context']
        mode, scope = spec['condition'], spec['scope']
        c = questions[i]
        refs = {}
        for _, _, sid, s in frozen.candidates(docs, ctx):
            if sid in key[i]:
                refs.setdefault(sid.split('.')[0], []).append(s)
        if scope == 'full':
            bodies = {k: docs[k]['body'] for k in ctx}
        else:
            bodies = {k: ' '.join(parts) for k, parts in refs.items()}
        result = evaluate(c, ctx, spec['visible'], mode, raw, bodies, refs)
        if scope == 'full':
            result['number_found'] = number_check(result['text'], result['cited'], docs)
        rows.append(c | dict(method=method, model=size, condition=mode, context=ctx, scope=scope) | result)

    for item in saved:
        ctx, raw = item['context'], item['output']
        spec = dict(id=item['case'], method=item['method'], scope='full', context=ctx, visible=list(range(1, len(ctx) + 1)))
        add(SAVED, spec | {'condition': 'direct'}, raw)
        for rule in RULES:
            add(SAVED, spec | {'condition': rule}, control(rule, raw, ctx, docs))
    for size in run.FAMILIES:
        log = json.loads((folder / run.filename(size)).read_text())
        validate(log, size, plan)
        for item in log['rows']:
            add(size, item, item['raw'])
            for variant, source in UNWRAP.items():
                if source == item['condition']:
                    add(size, item | {'condition': variant}, item['raw'])
            if size == '1.5B' and item['condition'] == 'direct' and item['scope'] == 'full':
                if item['raw'] != old[item['id'], item['method']]:
                    replay_changes[item['method']].append(item['id'])
        ordered = json.loads((folder / run.filename(size, True)).read_text())
        validate(ordered, size, ordered_plan, ordered=True)
        for item in ordered['rows']:
            add(size, item, item['raw'])
    return docs, rows, replay_changes


def counts(rows):
    ans = [r for r in rows if r['gold']]
    unknown = [r for r in rows if not r['gold']]
    single = [r for r in ans if len(r['gold']) == 1]
    bridge = [r for r in ans if len(r['gold']) == 2]
    keys = ['em', 'citation_complete', 'citations', 'grounded']
    if rows[0]['condition'] in ('json_steps', 'unwrap_steps'):
        keys += ['quoted_pass', 'key_pass', 'copied_pass', 'coverage_pass']

    def tally(group):
        return dict(n=len(group), parsed=sum(r['status'] != 'format' for r in group),
                    **{k: sum(r[k] for r in group) for k in keys})

    steps = [s for r in ans for s in r['steps']]
    two_note = tally(bridge)
    if rows[0]['condition'] in ('direct', 'ordered'):
        two_note.update(role_order=sum(r['role_order'] for r in bridge),
                        role_joint=sum(r['role_order'] and r['em'] for r in bridge))
    return dict(all=tally(ans), single=tally(single), bridge=two_note,
                statuses=dict(Counter(r['status'] for r in rows)),
                format_failures=dict(Counter(r['format_reason'] for r in rows if r['status'] == 'format')),
                abstain=sum(r['abstain'] for r in unknown), unanswerable=len(unknown),
                unknown_cited=sum(normalize(r['text']) == 'unknown' and bool(r['cited']) for r in unknown),
                claims=len(steps), in_note=sum(s['in_note'] for s in steps),
                in_key=sum(s['in_key'] for s in steps))


def delta(left, right):
    """Paired change in strict passes on answerable questions, right minus left."""
    for group in (left, right):
        require(len({r['id'] for r in group}) == len(group), 'Duplicate paired question')
    before = {r['id']: r['grounded'] for r in left if r['gold']}
    after = {r['id']: r['grounded'] for r in right if r['gold']}
    require(before.keys() == after.keys(), 'Unmatched questions')
    changes = {i: int(after[i]) - int(before[i]) for i in before}
    return dict(gained=[i for i, d in changes.items() if d > 0],
                lost=[i for i, d in changes.items() if d < 0],
                paired=paired_interval(changes))


def number_tokens(text):
    """Compare simple integers as whole tokens. Preserve signs and decimal parts."""
    tokens = re.findall(r'[+−-]?\d+(?:[.,]\d+)*|\w+', text.casefold())
    return [INTEGER_WORDS.get(t, t) for t in tokens]


def number_check(text, cited, docs):
    # Search only the cited note bodies. A linking note need not repeat the final value.
    tokens = number_tokens(text)
    if not any(re.fullmatch(r'\d+', t) for t in tokens) or not cited:
        return None
    for note in cited:
        if note not in docs:
            continue
        body = number_tokens(docs[note]['body'])
        if any(body[i:i+len(tokens)] == tokens for i in range(len(body) - len(tokens) + 1)):
            return True
    return False


def audit_numbers(rows, docs):
    checks = {}
    for r in rows:
        result = number_check(r['text'], r['cited'], docs)
        if result is not None:
            checks[r['id']] = dict(found=result, cited=r['cited'], text=r['text'],
                                   exact_set=r['citations'], gold=r['gold'])
    return checks


def unsupported_examples(rows, docs):
    # Post-hoc string check only. An overlap does not establish its cause.
    examples = {normalize(line.split('[')[0]) for line in reader.SYSTEM.splitlines()
                if re.search(r'\[\d+\]', line)}
    return [r['id'] for r in rows if normalize(r['text']) in examples and not any(
        ' ' + normalize(r['text']) + ' ' in ' ' + normalize(docs[k][field]) + ' '
        for k in r['context'] for field in ('title', 'body'))]


def summarize(rows, replay_changes, docs):
    groups = {}
    for row in rows:
        group = row['scope'], row['method'], row['model']
        groups.setdefault(group, {}).setdefault(row['condition'], []).append(row)
    result = dict(direct_replay_changes=replay_changes, comparisons=[], number_audit={})
    for (scope, method, size), arms in groups.items():
        baseline = 'direct' if size == SAVED else 'json_set'
        metrics = {a: counts(g) for a, g in arms.items()}
        changes = {a: delta(arms[baseline], g) for a, g in arms.items()
                   if a != baseline and a not in UNWRAP and a != 'ordered'}
        if scope == 'full':
            for arm in ('direct', 'ordered'):
                if arm in arms:
                    metrics[arm]['unsupported_examples'] = unsupported_examples(arms[arm], docs)
        if size == SAVED:
            result['number_audit'][method] = audit_numbers(arms['direct'], docs)
        else:
            bridges = [[r for r in arms[a] if r['kind'] == 'bridge'] for a in ('json_set', 'json_steps')]
            changes['ordered_vs_direct'] = delta(arms['direct'], arms['ordered'])
            changes['bridge_ordered_vs_direct'] = delta(
                *[[r for r in arms[a] if r['kind'] == 'bridge'] for a in ('direct', 'ordered')])
            changes['bridge_steps'] = delta(*bridges)
            changes['unwrapped_steps_vs_list'] = delta(arms['unwrap_set'], arms['unwrap_steps'])
            changes['bridge_unwrapped_steps_vs_list'] = delta(
                *[[r for r in arms[a] if r['kind'] == 'bridge'] for a in UNWRAP])
        result['comparisons'].append(dict(scope=scope, method=method, model=size,
                                          metrics=metrics, baseline=baseline, changes=changes))
    return result


def table(headers, values):
    return ['| ' + ' | '.join(headers) + ' |', '|:--|' + '--:|' * (len(headers) - 1),
            *['| ' + ' | '.join(map(str, row)) + ' |' for row in values], '']


def groups(summary, scope, controls=False):
    for item in summary['comparisons']:
        if item['scope'] == scope and (item['model'] == SAVED) == controls:
            yield LABELS[item['method']], item['model'], item


def render(summary, rows):
    lines = ['# Which citations survive verification?', '',
             '[Protocol](../../EXPERIMENT-3.md) · [Offline comparison](review.html) · '
             '[Counts and paired differences](metrics.json) · [1.5B traces](1.5B.json) · [3B traces](3B.json)', '',
             'Additional traces for the link-first control · [1.5B](1.5B-ordered.json) · [3B](3B-ordered.json)', '',
             'Each search method provides five frozen notes per question. The JSON list reports all sources '
             'together. JSON steps asks for a verbatim fact and its source for each part of the answer. '
             'Both JSON prompts have the same token budget. No output is repaired.', '',
             '## Primary comparison · 12 two-source questions', '',
             'Joint requires a normalized answer match and exactly the reference note IDs. '
             'Gains and losses compare steps with the JSON list on the same questions. '
             'Quoted joint also requires every submitted quote to occur in its assigned visible note. '
             'Parsed counts only check the JSON schema. A wrong source ID can pass that check.', '']
    comparisons = []
    for method, size, group in groups(summary, 'full'):
        metrics = group['metrics']
        changes = group['changes']['bridge_steps']
        step = metrics['json_steps']['bridge']
        comparisons.append([method, size, metrics['json_set']['bridge']['parsed'], step['parsed'],
                            *(metrics[k]['bridge']['grounded'] for k in run.LIMITS),
                            step['quoted_pass'], len(changes['gained']), len(changes['lost'])])
    lines += table(['Search', 'Size', 'List parsed', 'Steps parsed', 'Direct joint', 'List joint',
                    'Steps joint', 'Quoted joint', 'Gains', 'Losses'], comparisons)

    lines += ['## Full context · 60 answerable and 12 unanswerable', '',
              'Only abstention uses the 12 questions with no answer. Text is scored independently. '
              'All cited requires every reference note. Exact set also rejects extras. '
              'Invalid format and ID counts use all 72 cases. Output errors stay in the denominators.', '']
    values, quotes = [], []
    for method, size, group in groups(summary, 'full'):
        for arm, metrics in group['metrics'].items():
            a = metrics['all']
            if arm in ('json_steps', 'unwrap_steps'):
                quotes.append([method, size, LABELS[arm], metrics['claims'], metrics['in_note'],
                               metrics['in_key'], a['quoted_pass'], a['key_pass'], a['copied_pass']])
            if arm not in run.LIMITS:
                continue
            status = metrics['statuses']
            values.append([method, size, LABELS[arm], a['em'], a['citation_complete'], a['citations'],
                           a['grounded'], metrics['abstain'], status.get('format', 0), status.get('invalid_id', 0)])
    lines += table(['Search', 'Size', 'Output', 'Text', 'All cited', 'Exact set', 'Joint', 'Abstain',
                    'Format errors', 'Bad IDs'], values)
    lines += ['### Why the strict parser rejected output', '',
              'Counts use all 72 responses. Each rejected response contributes its first failure. '
              'Unreadable JSON includes surrounding Markdown. A bracketed source inside the answer '
              'also violates the schema. No source IDs are inferred from rejected responses.', '']
    failures = []
    for method, size, group in groups(summary, 'full'):
        for arm in ('json_set', 'json_steps'):
            errors = group['metrics'][arm]['format_failures']
            failures.append([method, size, LABELS[arm], ', '.join(
                f'{reason} ({n})' for reason, n in sorted(errors.items())) or '—'])
    lines += table(['Search', 'Size', 'Output', 'First error'], failures)
    lines += ['## Check the evidence attached to each step', '',
              'Claims count parsed steps on answerable questions. Each quote must occur in the assigned note '
              'for quoted joint. The final two columns each add a different check. Single-sentence requires '
              'every quote to fit inside one reference sentence. Full copy requires every reference sentence '
              'to appear in full in a quote from the right note, including punctuation. '
              'A short quote can pass the first test and miss evidence. A quote spanning two sentences can '
              'pass the second test alone. Neither check proves entailment. Unwrapping is exploratory.', '']
    lines += table(['Search', 'Size', 'Output', 'Claims', 'In assigned note', 'In one reference sentence',
                    'Quoted joint /60', 'Single-sentence joint /60', 'Full copy joint /60'], quotes)
    lines += ['## Post-hoc format sensitivity', '',
              'The primary parser requires one bare JSON object. After observing wrapped outputs, '
              'a secondary parser removes one outer Markdown code fence and unwraps a one-element array. '
              'It never fills a missing field, changes an ID or generates a new response. '
              'These rows reuse the original answers. Format errors count all 72 questions. '
              'UNKNOWN with a citation fails abstention even when the answer text is correct.', '']
    unwrapped = []
    for method, size, group in groups(summary, 'full'):
        for arm in UNWRAP:
            metrics = group['metrics'][arm]
            a = metrics['all']
            unwrapped.append([method, size, LABELS[arm], metrics['statuses'].get('format', 0),
                              a['em'], a['citation_complete'], a['citations'], a['grounded'],
                              metrics['abstain'], metrics['unknown_cited']])
    lines += table(['Search', 'Size', 'Output', 'Format errors', 'Text /60', 'All cited /60', 'Exact set /60',
                    'Joint /60', 'Abstain /12', 'Cited UNKNOWN /12'], unwrapped)
    lines += ['### Two-source questions with all five notes shown', '',
              'Each cell uses all 12 questions, including the case with a missing source. '
              'Both cited permits extras. The exact set excludes them.', '']
    bridges = []
    for method, size, group in groups(summary, 'full'):
        for arm, metrics in group['metrics'].items():
            if arm == 'ordered':
                continue
            b = metrics['bridge']
            bridges.append([method, size, LABELS[arm], b['parsed'], b['em'], b['citation_complete'],
                            b['citations'], b['grounded'], b.get('quoted_pass', '—')])
    lines += table(['Search', 'Size', 'Output', 'Parsed', 'Text', 'Both cited', 'Exact set', 'Joint',
                    'Quoted joint'], bridges)
    lines += ['## Post-hoc control · ask for the link first without JSON', '',
              'One instruction changes. Cite the source identifying the link first, then the source '
              'giving the final fact. Both arms retain the same direct examples and 32-token budget. '
              'Correct order requires exactly those two ranks, once each, in their assigned roles. '
              'The direct prompt never requested an order. Its order count is descriptive.', '']
    orders = []
    for method, size, group in groups(summary, 'full'):
        for arm in ('direct', 'ordered'):
            metrics = group['metrics'][arm]
            b = metrics['bridge']
            orders.append([method, size, LABELS[arm], b['em'], b['citations'], b['grounded'],
                           b['role_order'], b['role_joint'], metrics['single']['grounded'],
                           metrics['all']['grounded'], metrics['abstain']])
    lines += table(['Search', 'Size', 'Output', 'Text /12', 'Exact set /12', 'Joint /12',
                    'Correct order /12', 'Order + text /12', 'Joint /48 single', 'Joint /60', 'Abstain /12'], orders)
    lines += ['### Prompt example overlap', '',
              'A post-hoc check looks for the answer text of either direct example (12 metres or '
              'cobalt blue) when absent from all five titles and bodies. Compare normalized tokens, '
              'ignoring citations. An overlap is a reason to test different examples. Its cause is unknown.', '']
    examples = []
    for method, size, group in groups(summary, 'full'):
        ids = [group['metrics'][arm]['unsupported_examples'] for arm in ('direct', 'ordered')]
        examples.append([method, size, *[', '.join(items) or '—' for items in ids]])
    lines += table(['Search', 'Size', 'Direct IDs', 'Link first IDs'], examples)
    lines += ['## Diagnostic · supply both reference passages', '',
              'Only the 11 two-source questions per method with both notes retrieved qualify. '
              'The input contains only labeled sentences and their original titles and ranks. '
              'These scores use privileged evidence and are excluded from the primary results. '
              'The exploratory coverage column requires joint success and every reference sentence '
              'inside a claim with the right ID. Additional text and extra claims are allowed. '
              'Quoted joint rejects a header attached to an otherwise correct body quote.', '']
    diag = []
    for method, size, group in groups(summary, 'diagnostic'):
        for arm in (*run.LIMITS, *UNWRAP, 'ordered'):
            a = group['metrics'][arm]['bridge']
            diag.append([method, size, LABELS[arm], a['parsed'], a['em'], a['citation_complete'],
                         a['citations'], a['grounded'], a.get('quoted_pass', '—'), a.get('coverage_pass', '—'),
                         a.get('role_joint', '—')])
    lines += table(['Search', 'Size', 'Output', 'Parsed', 'Text', 'All cited', 'Exact set', 'Joint',
                    'Quoted joint', 'Coverage joint', 'Order + text'], diag)
    lines += ['### Four originally partial hybrid citations', '',
              'The cells show results with the reference passages. Each lists the cited IDs, '
              'whether the answer matched, and whether the exact set matched.', '']
    ids = ('a05', 'a17', 'c05', 'c11')
    diagnostic = {(r['id'], r['model'], r['condition']): r for r in rows
                  if r['method'] == 'graph_fusion' and r['scope'] == 'diagnostic'}

    def cell(r):
        flags = ['yes' if r[k] else 'no' for k in ('em', 'citations')]
        return ' · '.join([', '.join(r['cited']) or '—', *flags])

    lines += table(['Question', 'Required', 'Size', 'Direct', 'JSON list', 'JSON steps', 'Unwrapped list', 'Unwrapped steps', 'Link first'],
                   [[i, ', '.join(diagnostic[i, size, 'direct']['gold']), size,
                     *(cell(diagnostic[i, size, arm]) for arm in (*run.LIMITS, *UNWRAP, 'ordered'))]
                    for i in ids for size in run.FAMILIES])
    lines += ['## Controls · original 1.5B text held fixed', '',
              'These are post-processing simulations on the original 144 answers. Changing a citation '
              'can improve the score even when the rule ignores the content of the note. '
              'The two-note column makes that limitation visible.', '']
    rules = []
    for method, _, group in groups(summary, 'full', True):
        for arm, metrics in group['metrics'].items():
            a = metrics['all']
            rules.append([method, LABELS[arm], a['em'], a['citations'], a['grounded'],
                          metrics['single']['grounded'], metrics['bridge']['grounded'], metrics['abstain']])
    lines += table(['Search', 'Rule', 'Text /60', 'Exact set /60', 'Joint /60', 'Joint /48 single',
                    'Joint /12 bridge', 'Abstain /12'], rules)
    lines += ['## Numerical answers in cited notes', '',
              'For each original answer with a citation and a simple integer, look for the entire answer '
              'in at least one cited note body. Compare words and digits using the limited integer dictionary. '
              'Include unanswerable cases to catch unsupported numbers. This diagnostic never edits citations.', '']
    checks = []
    for method, by_id in summary['number_audit'].items():
        flagged = [i for i, v in by_id.items() if not v['found']]
        checks.append([LABELS[method], len(by_id), len(flagged), ', '.join(flagged) or '—',
                       sum(by_id[i]['exact_set'] is True for i in flagged)])
    lines += table(['Search', 'Checked /72', 'Flagged', 'Flagged IDs', 'Flags with exact set'], checks)
    lines += ['In b23, Hybrid cites B15, which says seven minutes. BM25 cites B19, which contains '
              '90 minutes. BM25 still misses the linking note B17. In a24, four bays appears in the cited '
              'note but does not establish charging power. A matching value cannot verify the whole answer.', '',
              '## Replay and limitations', '']
    for m, changed in summary['direct_replay_changes'].items():
        suffix = f" Changed IDs were {', '.join(changed)}." if changed else ''
        lines.append(f"- {LABELS[m]} reproduced {72-len(changed)}/72 original 1.5B direct responses verbatim.{suffix}")
    lines += ['', 'The two methods reuse the same questions. Keep them separate. '
              'The JSON arms differ in output length and evidence requirements. '
              'The direct arm also uses a different format, examples and token limit. '
              'The paired intervals in metrics.json are project bootstrap estimates of changes in joint pass rate '
              '(fractions, 5,000 draws). This is a small synthetic development set with no independent holdout.', '']
    return '\n'.join(lines)


def build(folder, check=False):
    docs, rows, changes = replay(folder)
    summary = summarize(rows, changes, docs)
    artifacts = {
        'REPORT.md': render(summary, rows),
        'metrics.json': json.dumps(summary, indent=2, allow_nan=False) + '\n',
        'review.html': citation_view.render(dict(notes=docs, rows=[r for r in rows if r['scope'] == 'full'])),
    }
    for name, content in artifacts.items():
        target = folder / name
        if check:
            require(target.is_file() and target.read_bytes() == content.encode(), f'Stale {target}')
        else:
            target.write_bytes(content.encode())
    print(f'Checked {len(rows)} scored rows including controls and format sensitivity.')


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--folder', type=Path, default=run.OUT)
    cli.add_argument('--check', action='store_true', help='compare with a clean in-memory rebuild')
    args = cli.parse_args()
    build(args.folder, args.check)
