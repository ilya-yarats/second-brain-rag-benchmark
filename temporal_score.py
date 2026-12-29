"""Offline verification of temporal choices, exact citations and policy controls."""
import argparse
import json
import re
from collections import Counter
from pathlib import Path

import bridge_score
import temporal_run as run
from benchmark import normalize
from example_run import contains
from report import require

WORDS = {'one': '1', 'two': '2', 'three': '3', 'four': '4', 'five': '5', 'seven': '7',
         'twelve': '12', 'fourteen': '14', 'twenty': '20', 'thirty': '30',
         'forty': '40', 'eighty': '80', 'ninety': '90'}
UNITS = {'b04': ('events per second',), 'b10': ('consecutive missed heartbeats', 'missed heartbeats',
                                               'heartbeats'),
         'b22': ('verified snapshots', 'snapshots')}
FIELDS = ('id', 'model', 'arm', 'order', 'method', 'visible', 'blocked', 'prompt', 'raw', 'text',
          'refs', 'match', 'complete', 'exact', 'joint', 'refusal', 'choice', 'reproduced', 'trace')
COMPARISONS = {'status': run.STATUS, 'date': ('before', 'after')}


def canonical(s):
    s = re.sub(r'\b' + run.ISO + r'\b', ' ', s)
    return ' '.join(WORDS.get(w, w) for w in normalize(s).split())


def mentions(case, text, value):
    """Diagnostic only. A bare number is allowed. In prose require the matching unit."""
    target = canonical(value)
    if not target:
        return False
    first = target.split()[0]
    if first.isnumeric() and text == first:
        return True
    if case in UNITS:
        return any(contains(text, first + ' ' + unit) for unit in UNITS[case])
    return contains(text, target)


def choice(item, text):
    norm = canonical(text)
    if norm == 'unknown':
        return 'unknown'
    if item['gold']:
        yes = mentions(item['id'], norm, item['target'])
        no = mentions(item['id'], norm, item['other'])
        if yes or no:
            return 'both' if yes and no else ('right' if yes else 'other')
    return 'unclassified'


def source_trace(method, visible_notes, text):
    if method != 'gate' or len(visible_notes) != 1 or normalize(text) in ('', 'unknown'):
        return []
    note = visible_notes[0]
    rule = note['body'].partition('\n')[2]
    return [note['rank']] if contains(rule, text) else []


def validate(log, size, plan, probe='main'):
    require({k: v for k, v in log.items() if k != 'rows'} == run.metadata(size, probe), 'Changed settings')
    rows = log.get('rows')
    require(isinstance(rows, list) and len(rows) == len(plan), 'Incomplete prediction log')
    for row, (fp, _) in zip(rows, plan, strict=True):
        require(type(row) is dict and set(row) == {'prompt', 'raw'} and row['prompt'] == fp
                and type(row['raw']) is str, 'Missing, changed or reordered input')
    return {r['prompt']: r['raw'] for r in rows}


def grade(item, raw):
    visible = [note for note in item['context'] if note['rank'] in item['visible']]
    score = bridge_score.evaluate(item | dict(context=visible), raw)
    return score | dict(choice=choice(item, score['text']),
                        trace=source_trace(item['method'], visible, score['text']))


def replay(folder, sizes=None):
    design = [r for r, _ in run.design()]
    plan = run.jobs()
    result = []
    for size in sizes or run.prior.FAMILIES:
        outputs = validate(json.loads((folder / f'{size}.json').read_text()), size, plan)
        old = json.loads((run.prior.OUT / f'{size}.json').read_text())
        hybrid = {r['id']: r for r in old['rows'] if (r['scope'], r['method'], r['condition'])
                  == ('full', 'graph_fusion', 'direct')}
        for item in design:
            # The software refusal is distinct from the model's own abstentions.
            raw = 'UNKNOWN' if item['blocked'] else outputs[item['prompt']]
            reproduced = None
            if item['arm'] == 'original' and item['method'] == 'direct':
                previous = hybrid[item['id']]
                require(item['prompt'] == previous['prompt'], 'Changed historical input')
                reproduced = raw == previous['raw']
            result.append(item | grade(item, raw) | dict(model=size, reproduced=reproduced))
    return result


def tally(rows):
    totals = bridge_score.tally(rows)
    choices = Counter(r['choice'] for r in rows)
    totals.update({k: choices[k] for k in ('right', 'other', 'both', 'unknown', 'unclassified')})
    return totals | dict(
        blocked=sum(r['blocked'] for r in rows),
        cited=sum(bool(r['refs']) for r in rows),
        cited_only=sum(bool(r['refs']) and not normalize(r['text']) for r in rows),
        alternative_ref=sum(r['alternative_rank'] in r['refs'] for r in rows),
        value_joint=sum(r['choice']=='right' and r['exact'] for r in rows),
        right_bad_source=sum(r['choice']=='right' and not r['exact'] for r in rows),
        trace=sum(bool(r['trace']) for r in rows),
        trace_joint=sum(bool(r['trace']) and r['trace']==r['gold'] and r['match'] for r in rows))


def index(rows):
    g = {(r['id'], r['arm'], r['order']):r for r in rows}
    require(len(g)==len(rows), 'Duplicate observation')
    return g


def contrast(g, ids, arms, orders=run.ORDERS):
    bundles = {i:[g[i, a, o] for a in arms for o in orders] for i in ids}
    def all_pass(test):
        return [i for i, rs in bundles.items() if all(test(r) for r in rs)]
    return dict(n=len(ids), text=all_pass(lambda r:r['match']),
                value=all_pass(lambda r:r['choice']=='right'),
                joint=all_pass(lambda r:r['joint']),
                value_joint=all_pass(lambda r:r['choice']=='right' and r['exact']),
                trace_joint=all_pass(lambda r:r['match'] and r['trace']==r['gold']))


def compare(pairs):
    def count(test):
        return sum(test(a,b) for a,b in pairs)
    return dict(n=len(pairs),
                same_prompt=count(lambda a,b:a['prompt']==b['prompt']),
                text_changed=count(lambda a,b:normalize(a['text'])!=normalize(b['text'])),
                refs_only=count(lambda a,b:normalize(a['text'])==normalize(b['text'])
                                and set(a['refs'])!=set(b['refs'])),
                both_match=count(lambda a,b:a['match'] and b['match']),
                lost=count(lambda a,b:a['match'] and not b['match']),
                gained=count(lambda a,b:not a['match'] and b['match']),
                both_right=count(lambda a,b:a['choice']==b['choice']=='right'),
                value_lost=count(lambda a,b:a['choice']=='right' and b['choice']!='right'),
                value_gained=count(lambda a,b:a['choice']!='right' and b['choice']=='right'),
                right_to_other=count(lambda a,b:a['choice']=='right' and b['choice']=='other'))


def method_stats(rows, method):
    data = [r for r in rows if r['method']==method]
    g = index(data)
    ids = sorted({r['id'] for r in data})
    require(len(ids)==12 and len(g)==(168 if method=='gate' else 180), 'Incomplete method')
    by_arm = {k:tally([r for r in data if r['arm']==k]) for k in dict.fromkeys(r['arm'] for r in data)}
    contrasts = {}
    for label, arms in COMPARISONS.items():
        primary = contrast(g, ids, arms)
        primary['one_order'] = {o:contrast(g, ids, arms, [o]) for o in run.ORDERS}
        primary['switch'] = compare([(g[i,arms[0],o], g[i,arms[1],o]) for i in ids for o in run.ORDERS])
        contrasts[label] = primary
    edit = compare([(g[i,'after',o],g[i,'edited',o]) for i in ids for o in run.ORDERS])
    order = {a:compare([(g[i,a,'orig'],g[i,a,'reverse']) for i in ids]) for a in run.CORE}
    substantive = [r for r in data if r['arm'] in run.CORE]
    unique = {}
    for r in substantive:
        first = unique.setdefault(r['prompt'], r)
        require((first['raw'], first['target'], first['gold']) == (r['raw'], r['target'], r['gold']),
                'One reader input has multiple answers or targets')
    # All five question states, using the order printed in the fixture exactly once.
    distinct = [r for r in substantive if r['order']=='orig']
    positions = {k:tally([r for r in substantive if r['context'][j]['rank']==r['gold'][0]])
                 for j,k in enumerate(('first','last'))} if method!='gate' else {}
    return dict(by_arm=by_arm, contrasts=contrasts, edit=edit, order=order, positions=positions,
                answerable=tally(substantive), distinct_inputs=tally(list(unique.values())),
                first_order=tally(distinct),
                negatives=tally([r for r in data if r['arm'] in run.NEGATIVE]))


def summarize(rows):
    stats = {}
    for size in dict.fromkeys(r['model'] for r in rows):
        subset = [r for r in rows if r['model']==size]
        previous = [r for r in subset if r['reproduced'] is not None]
        methods = {m:method_stats(subset,m) for m in run.METHODS}
        for m in run.METHODS[1:]:
            for label in COMPARISONS:
                base = methods['direct']['contrasts'][label]
                test = methods[m]['contrasts'][label]
                test['vs_direct'] = {key:dict(gained=sorted(set(test[key])-set(base[key])),
                                              lost=sorted(set(base[key])-set(test[key])))
                                     for key in ('text','value','joint','value_joint')}
        stats[size] = dict(n=len(subset), unique=len({r['prompt'] for r in subset if not r['blocked']}),
                           blocked=sum(r['blocked'] for r in subset), reproduced=sum(r['reproduced'] for r in previous),
                           historical=len(previous), methods=methods,
                           gate_distinct={k:tally([r for r in subset if r['arm']==k and
                                                  r['method']=='gate' and r['order']=='orig'])
                                          for k in run.CORE})
    return stats


OBSOLETE = re.compile(r'\b(?:archived|ended|expired|former|obsolete|retired|superseded|withdrawn)\b', re.I)


def veto(context, text):
    """A present-tense warning based only on visible wording, for the free-text probe."""
    value = canonical(text)
    if not value or value == 'unknown':
        return False
    hits = [n for n in context if contains(canonical(n['body']), value)]
    return bool(hits) and all(OBSOLETE.search(n['title']+' '+n['body']) for n in hits)


def replay_extra(folder, probe, sizes=None):
    require(probe in ('deletions', 'interior', 'remedies'), 'Expected supplemental input')
    plan = run.jobs(probe)
    design = [r for r, _ in run.DESIGNS[probe]()]
    rows = []
    for size in sizes or run.prior.FAMILIES:
        log = json.loads(run.log_path(folder, size, probe).read_text())
        raw = validate(log, size, plan, probe)
        for item in design:
            result = grade(item, raw[item['prompt']])
            rows.append(item | result | dict(model=size, reproduced=None))
    return rows


def deletion_stats(rows, deletions):
    results = {}
    probe = [r for r in rows if r['arm']=='original'] + deletions
    for size in dict.fromkeys(r['model'] for r in probe):
        values = {}
        for name in ('original','no_retired','no_current'):
            for method in ('direct','guided'):
                sample = [r for r in probe if (r['model'],r['method'],r['arm'])==(size,method,name)]
                require(len(sample)==12, 'Probe sample incomplete')
                stats = tally(sample)
                stats['mentions_retired'] = sum(mentions(r['id'],canonical(r['text']),r['other']) for r in sample)
                if method == 'direct':
                    withheld = [r for r in sample if veto(r['context'],r['text'])]
                    stats.update(withheld=[r['id'] for r in withheld],
                                 lost_value=sum(r['choice']=='right' for r in withheld),
                                 lost_text=sum(r['match'] for r in withheld),
                                 refusals_after=stats['refusal']+len(withheld))
                values.setdefault(name,{})[method] = stats
        results[size] = values
    return results


def interior_stats(rows, interior, method='direct'):
    results = {}
    for size in dict.fromkeys(r['model'] for r in interior):
        sample = [r for r in interior if r['model']==size and r['method']==method]
        require(len(sample)==48, 'Missing interior control')
        g = index(sample)
        main = index([r for r in rows if r['model']==size and r['method']==method])
        ids = sorted({r['id'] for r in sample})
        arms = ('mid_before', 'mid_after')
        tests = contrast(g,ids,arms)
        tests['unique'] = len({r['prompt'] for r in sample})
        tests['presentations'] = tally(sample)
        base = contrast(main,ids,('before','after'))
        tests['by_arm'] = {a:tally([r for r in sample if r['arm']==a]) for a in arms}
        tests['vs_boundary'] = {k:dict(gained=sorted(set(tests[k])-set(base[k])),
                                        lost=sorted(set(base[k])-set(tests[k])))
                                for k in ('text','value','joint','value_joint')}
        tests['paired'] = compare([(main[i,a[4:],o],g[i,a,o]) for i in ids
                                   for a in arms for o in run.ORDERS])
        results[size] = tests
    return results


def report(stats, probe, interior, remedies):
    lines = ['# Experiment 8 · Which version applies?', '',
             '[Protocol and interpretation](../../EXPERIMENT-8.md) · [Offline viewer](review.html) · '
             '[Metrics](metrics.json) · [Main observations](observations.json) · [Deletion probe](deletions.json) · '
             '[Interior dates](interior.json) · [Follow-up](remedies.json)', '',
             '## Switch tests', '',
             'A question passes a switch only when all four outputs pass. The status switch flips '
             'only current and retired labels. The date switch changes the question across the validity '
             'boundary. Each of the two states is presented in both orders with source IDs attached. '
             'Each denominator is 12 questions. Text uses normalized exact match. Value counts only '
             'the expected candidate mentioned, allowing number variants and some longer replies. '
             'Joint requires the exact text and the exact citation set. The gate gives the model '
             'one note and reuses its reply across orders.', '']
    table = bridge_score.table
    groups = [(s,m,d) for s,v in stats.items() for m,d in v['methods'].items()]
    switches = [(s,m,k,v) for s,m,d in groups for k,v in d['contrasts'].items()]
    table(lines, ['Size','Prompt','Switch','Text','Value','Joint','Value + rank','Text question IDs'],
          ([s,m,k,*[len(v[t]) for t in ('text','value','joint','value_joint')],
            bridge_score.display(v['text'])] for s,m,k,v in switches))
    lines += ['The next comparison shows both states correct with just one order, then questions '
              'gained and lost versus direct under the all-four criterion. This separates some of the '
              'benefit of removing a competing rule from the effect of order normalization.', '']
    table(lines, ['Size','Prompt','Switch','Text orig /12','Text rev /12','Gain','Loss',
                  'Value orig /12','Value rev /12','Gain','Loss'],
          ([s,m,k,*[n for metric in ('text','value') for n in (
              len(v['one_order']['orig'][metric]),len(v['one_order']['reverse'][metric]),
              len(v['vs_direct'][metric]['gained']) if m!='direct' else '—',
              len(v['vs_direct'][metric]['lost']) if m!='direct' else '—')]] for s,m,k,v in switches))
    lines += ['## Additional direct check away from the boundaries', '',
              'The original question dates match dates printed on the two records. On 17 March '
              'and 17 October neither date is printed. Compare both dates and both orders together. '
              'Value gains and losses use the boundary test as baseline.', '']
    table(lines, ['Size','Text /12','Value /12','Joint /12','Value + rank /12','Value gained','Value lost',
                  'March value /24','October value /24'],
          ([s,*[len(g[k]) for k in ('text','value','joint','value_joint')],
            *[len(g['vs_boundary']['value'][k]) for k in ('gained','lost')],
            *[g['by_arm'][k]['right'] for k in ('mid_before','mid_after')]] for s,g in interior.items()))
    lines += ['## Follow-up using the same dates inside the intervals', '',
              'After observing the direct results, rerun these inputs with the existing instruction '
              'and validity filter. Direct below reuses the preceding control. For the filter, '
              'both orders give the same input. The last three columns count presentations '
              'including repeated inputs. Each question still needs all four for a switch pass.', '']
    table(lines, ['Size','Method','Inputs','Text /12','Value /12','Joint /12','Value + rank /12',
                  'March value /24','October value /24','Value /48','Joint /48','Refused /48'],
          ([s,m,g['unique'],*[len(g[k]) for k in ('text','value','joint','value_joint')],
            *[g['by_arm'][a]['right'] for a in ('mid_before','mid_after')],
            g['presentations']['right'],g['presentations']['joint'],g['presentations']['refusal']]
           for s in stats for m in run.METHODS
           for g in [interior[s] if m=='direct' else remedies[m][s]]))
    lines += ['## Individual conditions', '',
              'Original contains the 12 unchanged five-note Hybrid contexts. Each controlled '
              'condition has 12 questions in both orders. Other is the inapplicable value, which '
              'can be the future value on a historical question. Alt ref counts citations '
              'to the other version, including the hidden rank after filtering. Exact rank rejects extras. All rows count presentation conditions, '
              'including repeated filtered inputs.', '']
    table(lines, ['Size','Prompt','State','N','Value','Other','Both','Unknown text','Unclassified',
                  'Exact text','Exact rank','Alt ref','Joint','Value + rank'],
          ([s,m,k,*[a[key] for key in ('n','right','other','both','unknown','unclassified','match',
                                      'exact','alternative_ref','joint','value_joint')]]
           for s,m,d in groups for k,a in d['by_arm'].items() if k not in run.NEGATIVE))
    lines += ['## Accuracy and abstention together', '',
              'The five answerable controlled states each contribute two orders. The 48 negative '
              'controls are counted separately. The filter collapses equivalent inputs. '
              'Value + rank requires an unambiguous target mention and exactly the applicable rank.', '']
    table(lines, ['Size','Prompt','Value /120','Text /120','Joint /120','Value + rank /120',
                  'Absent rank /120','Clean refusal /48','Software /48'],
          ([s,m,*[d['answerable'][k] for k in ('right','match','joint','value_joint','invalid')],
            d['negatives']['refusal'],d['negatives']['blocked']] for s,m,d in groups))
    lines += ['## Changes that should leave the answer alone', '',
              'Keep the question on 1 July. Only the edit date of the expired record moves forward. '
              'The validity periods stay fixed. A text change need not be a switch between values. '
              'Lost and gained use exact text. Wrong switch requires a change from the right value '
              'to the other value. The filtered inputs are identical across this edit.', '']
    table(lines, ['Size','Prompt','Pairs','Changed','Refs only','Lost','Gained','Wrong switch','Same input'],
          ([s,m,*[d['edit'][k] for k in ('n','text_changed','refs_only','lost','gained',
                                         'right_to_other','same_prompt')]] for s,m,d in groups))
    lines += ['For the order check, reverse the two blocks in each of the five answerable states. '
              'Position columns count unambiguous target mentions over 60 presentations each. '
              'The filtered reader never sees the two records together.', '']
    table(lines, ['Size','Prompt','Value first /60','Value last /60','Changed /60','Refs only /60',
                  'Both exact texts /60','Same inputs /60'],
          ([s,m,*[d['positions'][pos]['right'] if d['positions'] else '—' for pos in ('first','last')],
            *[sum(p[k] for p in d['order'].values()) for k in ('text_changed','refs_only','both_match',
                                                              'same_prompt')]] for s,m,d in groups))
    lines += ['## Missing or conflicting evidence', '',
              'Only uncited UNKNOWN passes. Each column is out of 12, using a single order. '
              'The gate blocks all four types before any model call. Its score is a software check.', '']
    table(lines, ['Size','Prompt','Retired only','Future only','Gap','Overlap','Total /48','Software blocks'],
          ([s,m,*[d['by_arm'][k]['refusal'] for k in run.NEGATIVE],d['negatives']['refusal'],
            d['negatives']['blocked']] for s,m,d in groups))
    lines += ['A failed refusal may be an answer with a citation, an unsupported number or '
              'even a bare reference. The last column below counts references with no answer words. '
              'It is a subset of the preceding citation count. Each row uses all 48 negative cases.', '']
    table(lines, ['Size','Prompt','Failed refusal','Any citation','Citation only'],
          ([s,m,v['n']-v['refusal'],v['cited'],v['cited_only']]
           for s,m,d in groups for v in [d['negatives']]))
    lines += ['## Separate source trace from the gate', '',
              'Use each available rule in the original order, counting 12 questions per state. '
              'The program proposes the single eligible rank only for a contiguous answer span '
              'in its rule body. Raw joint uses only the model citation. Trace joint compares the '
              'unchanged model text with the separately supplied rank. After and edited have the '
              'same eligible note, so these two states reuse replies.', '']
    table(lines, ['Size','State','Text /12','Value /12','Raw joint /12','Trace proposed /12','Trace joint /12'],
          ([s,a,*[r[k] for k in ('match','right','joint','trace','trace_joint')]]
           for s,v in stats.items() for a,r in v['gate_distinct'].items()))
    lines += ['Counting each distinct filtered input only once gives four states per question. '
              'The trace is a separate program attribution. It cannot establish that the reader '
              'used the rule or that an arbitrary sentence is fully supported by it.', '']
    table(lines, ['Size','Unique inputs','Value','Text','Raw joint','Unseen rank','Trace joint'],
          ([s,*[d['distinct_inputs'][k] for k in ('n','right','match','joint','invalid','trace_joint')]]
           for s,m,d in groups if m=='gate'))
    lines += ['## Additional probe on the original five notes', '',
              'Keep every other note and its printed rank. Original is repeated here for comparison. '
              'Removing the retired record should preserve the current answer. Removing the current '
              'record should produce a clean refusal. The last three columns apply a post-hoc warning '
              'only to the direct replies. They never change a raw model score. Lost value counts an '
              'unambiguous target mention that the warning would suppress.', '']
    table(lines, ['Size','State','Prompt','N','Value','Retired mention','Retired ref','Refusal',
                  'Withheld','Lost value','Refusal after'],
          ([s,k,m,r['n'],r['right'] if k!='no_current' else '—',r['mentions_retired'],
            r['alternative_ref'],r['refusal'],len(r['withheld']) if m=='direct' else '—',
            r.get('lost_value','—'),r.get('refusals_after','—')]
           for s,v in probe.items() for k,methods in v.items() for m,r in methods.items()))
    lines += ['## Reproduction', '',
              'Main calls exclude software blocks and repeated inputs. The additional probe uses '
              '48 calls per size for deletions and 48 for direct dates inside the intervals. The '
              'follow-up adds 48 guided and 24 filtered calls per size. Historical matches '
              'refer to raw Experiment 3 strings.', '']
    table(lines, ['Size','Main calls','Main observations','Blocked','Deletions','Interior','Follow-up','Historical','Matches'],
          ([s,v['unique'],v['n'],v['blocked'],48,interior[s]['unique'],sum(z[s]['unique'] for z in remedies.values()),
            v['historical'],v['reproduced']] for s,v in stats.items()))
    return '\n'.join(lines)


def build(folder, check=False):
    from temporal_view import render
    rows = replay(folder)
    deletions = replay_extra(folder,'deletions')
    interior = replay_extra(folder,'interior')
    extra = replay_extra(folder,'remedies')
    remedies = {m:interior_stats(rows,extra,m) for m in ('guided','gate')}
    main = summarize(rows)
    probe = deletion_stats(rows,deletions)
    dates = interior_stats(rows,interior)
    def encode(value):
        return json.dumps(value, indent=2, ensure_ascii=False, allow_nan=False)+'\n'
    def observations(items):
        return encode([{k:r[k] for k in FIELDS} for r in items])
    files = {'observations.json':observations(rows),'deletions.json':observations(deletions),
             'interior.json':observations(interior), 'remedies.json':observations(extra),
             'metrics.json':encode(dict(models=main, deletions=probe, interior=dates, remedies=remedies)),
             'REPORT.md':report(main,probe,dates,remedies), 'review.html':render(rows+deletions+interior+extra)}
    for name, content in files.items():
        dest = folder/name
        if check:
            require(dest.read_bytes()==content.encode(), f'{name} is stale')
        else:
            dest.write_text(content)
    print(f'Checked {len(rows)} primary conditions and {len(deletions)+len(interior)+len(extra)} additional controls.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder,args.check)
