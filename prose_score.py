"""Offline replay for Experiment 9. No model loading or network for scoring."""
import argparse
import json
from collections import defaultdict
from pathlib import Path

import prose_rules as rules
import prose_run as run
from bridge_score import table
from report import require

SIZES = {'1.5B': '1', '3B': '3'}
EXTRACT = ('first', 'cues', '1.5B', '3B', 'guard1', 'guard3')
SELECT = (*EXTRACT, 'direct1', 'direct3', 'oracle')


def load_predictions(folder, split, size):
    log = json.loads((folder/run.filename(size, split)).read_text())
    rows = log.pop('rows')
    plan = run.jobs(split)
    require(log == run.metadata(size, split), 'Changed model, data or settings')
    require(isinstance(rows, list) and len(rows)==len(plan), 'Incomplete generation')
    result = {}
    for (key, _), row in zip(plan, rows, strict=True):
        require(type(row) is dict and set(row)=={'prompt','raw'} and row['prompt']==key
                and type(row['raw']) is str, 'Missing, changed or reordered prompt')
        result[key] = row['raw']
    return result


def extract(item, raw):
    body = item['body']
    simple = rules.cues(body)
    for method, pred in [('first',rules.first(body)), ('cues',simple)]:
        yield item | dict(method=method, pred=pred, correct=pred==item['gold'], raw=None,
                          valid=True, strict=None, fallback=False)
    for size, suffix in SIZES.items():
        text = raw[size]
        pred, ok = rules.parse_period(text)
        strict, exact = rules.parse_period(text, strict=True)
        yield item | dict(method=size, pred=pred, correct=ok and pred==item['gold'], raw=text,
                          valid=ok, strict=exact and strict==item['gold'], fallback=False)
        guarded = rules.cues(body, pred)
        yield item | dict(method='guard'+suffix, pred=guarded, correct=guarded==item['gold'], raw=None,
                          valid=True, strict=None, fallback=simple is None and guarded is not None)


def decide(item, periods, raw):
    for method in (*EXTRACT, 'oracle'):
        inputs = {i:periods[item['id'], i, method] for i in item['ranks']}
        pred = rules.choose(inputs, item['stamp'])
        yield item | dict(method=method, pred=pred, correct=pred==item['gold'], raw=None,
                          unresolved=any(p is None for p in inputs.values()))
    for size, suffix in SIZES.items():
        pred = rules.parse_choice(raw[size], item['ranks'])
        yield item | dict(method='direct'+suffix, pred=pred, correct=pred==item['gold'],
                          raw=raw[size], unresolved=None)


def replay(folder):
    extractions, decisions, periods = [], [], {}
    for split in run.DATA:
        logs = {size:load_predictions(folder,split,size) for size in SIZES}

        def answers(msg):
            fp = run.prior.fingerprint(msg)
            return {k:v[fp] for k,v in logs.items()}

        for item, msg in run.extracts(split):
            for row in extract(item, answers(msg)):
                extractions.append(row)
                if split=='test' and row['arm']=='plain':
                    periods[row['id'],row['rank'],row['method']] = row['pred']
                    periods[row['id'],row['rank'],'oracle'] = row['gold']
        if split=='test':
            for item, msg in run.selections():
                decisions.extend(decide(item, periods, answers(msg)))
    return extractions, decisions


def extraction_counts(rows):
    known = [r for r in rows if r['gold']]
    other = [r for r in rows if not r['gold']]
    require((len(known),len(other))==(24,6), 'Extraction denominators')
    return dict(
        exact=sum(r['correct'] for r in known),
        start=sum(bool(r['pred']) and r['pred'][0]==r['gold'][0] for r in known),
        end=sum(bool(r['pred']) and r['pred'][1]==r['gold'][1] for r in known),
        wrong=sum(bool(r['pred']) and not r['correct'] for r in known),
        missed=sum(r['pred'] is None and r['valid'] for r in known),
        invalid=sum(not r['valid'] for r in known),
        strict=sum(r['strict'] is True for r in known) if rows[0]['method'] in SIZES else None,
        refused=sum(r['correct'] for r in other),
        invented=sum(bool(r['pred']) for r in other),
        malformed=sum(not r['valid'] for r in other),
        fallback=sum(r['fallback'] for r in rows),
        fallback_correct=sum(r['fallback'] and r['correct'] for r in rows))


def extraction_stats(rows):
    by_arm = {arm:[r for r in rows if r['arm']==arm] for arm in ('plain','noise')}
    pairs = list(zip(*by_arm.values(),strict=True))
    require(all((a['id'],a['rank'],a['gold'])==(b['id'],b['rank'],b['gold']) for a,b in pairs),
            'Unpaired date perturbation')
    def ids(test):
        return [f"{a['id']}/{a['rank']}" for a,b in pairs if a['gold'] and test(a,b)]
    return dict(plain=extraction_counts(by_arm['plain']), noise=extraction_counts(by_arm['noise']),
                lost=ids(lambda a,b:a['correct'] and not b['correct']),
                gained=ids(lambda a,b:not a['correct'] and b['correct']),
                changed=ids(lambda a,b:(a['pred'],a['valid'])!=(b['pred'],b['valid'])))


def choice_stats(rows):
    present = [r for r in rows if r['gold']]
    missing = [r for r in rows if not r['gold']]
    groups = defaultdict(list)
    for row in rows:
        groups[row['id'],row['probe']].append(row)
    require((len(present),len(missing),len(groups))==(56,22,42), 'Decision denominators')
    def passing(want):
        return sum(bool(rs[0]['gold'])==want and all(r['correct'] for r in rs) for rs in groups.values())
    pairs = sorted(i for i,t in groups if t=='early')
    require(len(pairs)==12, 'Missing paired dates')
    return dict(
        picked=passing(True), refused=passing(False),
        interior=[i for i in pairs if all(r['correct'] for t in ('early','late') for r in groups[i,t])],
        edge=sum(t=='edge' and all(r['correct'] for r in rs) for (i,t),rs in groups.items()),
        right=sum(r['correct'] for r in present), wrong=sum(r['pred'] in (1,2) and not r['correct'] for r in present),
        skipped=sum(r['pred'] is None for r in present),
        unresolved=sum(bool(r['unresolved']) for r in present),
        invalid=sum(r['pred']==-1 for r in present),
        abstained=sum(r['correct'] for r in missing),
        unsupported=sum(r['pred'] in (1,2) for r in missing),
        malformed=sum(r['pred']==-1 for r in missing),
        conflict=sum(r['correct'] for r in missing if r['probe']=='edge'),
        incomplete=sum(r['correct'] and bool(r['unresolved']) for r in missing if r['probe']=='edge'),
        changed=sum(len(rs)==2 and rs[0]['pred']!=rs[1]['pred'] for rs in groups.values()))


def summarize(extractions, decisions):
    return dict(extraction={s:{m:extraction_stats([r for r in extractions
                                                  if r['split']==s and r['method']==m])
                               for m in EXTRACT} for s in run.DATA},
                decisions={m:choice_stats([r for r in decisions if r['method']==m]) for m in SELECT})


def review_days(extractions):
    """Extra diagnostic. Freeze predictions and inspect membership near each true boundary."""
    from datetime import date, timedelta
    out = {}
    for method in EXTRACT:
        sample = [r for r in extractions if r['method']==method and r['split']=='test'
                  and r['arm']=='plain' and r['gold']]
        false_live, false_inactive, absent = [], [], []
        for row in sample:
            lo, hi = map(date.fromisoformat, row['gold'])
            key = f"{row['id']}/{row['rank']}"
            if row['pred'] is None:
                absent.append(key)
                continue
            for day in (lo-timedelta(days=1), lo, hi, hi+timedelta(days=1)):
                target = lo <= day <= hi
                live = row['pred'][0] <= day.isoformat() <= row['pred'][1]
                if target != live:
                    (false_live if live else false_inactive).append([key,day.isoformat()])
        out[method] = dict(extended=false_live, shortened=false_inactive, missing=absent)
    return out


def report(metrics):
    lines = ['# Experiment 9 · Recovering the dates of a rule', '',
             '[Protocol and examples](../../EXPERIMENT-9.md) · [Offline comparison](review.html) · '
             '[Metrics](metrics.json) · [Intervals](extractions.json) · [Decisions](decisions.json)', '',
             '## Held-out paragraphs', '',
             'There are 24 bounded versions of 12 policies and six more records without a trustworthy '
             'complete interval. Exact requires both inclusive dates. Wrong means a well-formed '
             'but incorrect pair. Skip is a refusal. Invalid includes malformed or reversed ranges. '
             'On the six controls a model must say UNKNOWN. An invented interval is any accepted '
             'pair for a control. Invalid control outputs receive no credit.', '',
             'First reads the first two fully specified dates. Cues uses language patterns. '
             'Guard1 and guard3 use cues first and check a 1.5B or 3B fallback against '
             'the text. Strict on the model rows requires the requested separator as well as '
             'the right dates. See the protocol for the development-time parser decision.', '']
    test = metrics['extraction']['test']
    table(lines,['Method','Exact /24','Start','End','Wrong','Skip','Invalid','Strict /24',
                 'Refused /6','Invented','Invalid /6','Fallback right / used'],
          ([m,*[v[k] for k in ('exact','start','end','wrong','missed','invalid')],
            v['strict'] if m in SIZES else '—',v['refused'],v['invented'],v['malformed'],
            f"{v['fallback_correct']} / {v['fallback']}" if m.startswith('guard') else '—']
           for m,d in test.items() for v in [d['plain']]))
    lines += ['## Does a scanning date change the interval?', '',
              'Add only the first sentence about scanning the document in 2029. Changed, lost and '
              'gained refer to the same 24 answerable paragraphs. Changed compares parsed dates '
              'and validity of the output format. The scan comes after every rule. '
              'This makes the first-two method reject backwards pairs.', '']
    table(lines,['Method','Plain /24','Scan /24','Changed','Lost','Gained','Wrong with scan',
                 'Refused /6','Invented','Invalid on controls'],
          ([m,d['plain']['exact'],d['noise']['exact'],len(d['changed']),len(d['lost']),len(d['gained']),
            *[d['noise'][k] for k in ('wrong','refused','invented','malformed')]] for m,d in test.items()))
    lines += ['## Selecting the source on the question date', '',
              'Use the original prose. Direct1 and direct3 choose a numbered source from text '
              'in one model call per presentation. The other methods reuse intervals across dates '
              'and orders. Oracle uses gold intervals. Both orders required where available. '
              'Interior requires both dates in both orders. Edge covers four handovers, four gaps '
              'and four overlaps. A shift in the chosen rank, a refusal or a format failure can '
              'all change the parsed choice under reversal.', '']
    choices = metrics['decisions']
    table(lines,['Method','Picked /28','Refused /14','Interior /12','Edge /12','Order changes /36'],
          ([m,d['picked'],d['refused'],len(d['interior']),d['edge'],d['changed']] for m,d in choices.items()))
    lines += ['Counting presentations separately, a program refusal can result from a missed period '
              'in either version. Of 22 unsupported presentations, 16 have a gap or overlap, '
              'and six have a single incomplete, unapproved or otherwise inadequate record. '
              '“Unresolved” counts refusals on the 16 caused by missing predictions. It does not '
              'show that the system recognized a conflict. The common singleton date falls outside '
              'the proposed periods, so use the first table to assess recognition of rejected plans.', '']
    table(lines,['Method','Right /56','Wrong','Skipped','Invalid','Refused /22','Unsupported choice',
                 'Invalid /22','Gap or overlap refused /16','Unresolved'],
          ([m,*[d[k] for k in ('right','wrong','skipped','invalid','abstained','unsupported',
                              'malformed','conflict')],d['incomplete'] if not m.startswith('direct') else '—']
           for m,d in choices.items()))
    lines += ['## Additional boundary audit', '',
              'After inspecting the wording, test membership on the first and last valid days and '
              'on the adjacent days just outside each period. These are checks on saved dates, '
              'without new model calls. A missing pair is counted separately and yields no tested days. '
              'Extended counts an outside day accepted. Shortened counts a valid day rejected. '
              'These counts are local to the individual record, independent of overlapping records.', '']
    table(lines,['Method','Missing pairs /24','Days tested','Extended','Shortened'],
          ([m,len(d['missing']),4*(24-len(d['missing'])),len(d['extended']),len(d['shortened'])]
           for m,d in metrics['boundary'].items()))
    lines += ['## Development only', '',
              'The development split informed the rules and parser. Do not pool it with the test.', '']
    table(lines,['Method','Plain /24','Scan /24','Refused /6','Scan refused /6'],
          ([m,d['plain']['exact'],d['noise']['exact'],d['plain']['refused'],d['noise']['refused']]
           for m,d in metrics['extraction']['dev'].items()))
    lines += ['Both readers generated 60 development and 60 test interval responses each, '
              'then 78 direct source choices each. The four logs contain 396 generations. '
              'The 720 extraction rows and 702 source decisions also include software, '
              'reused predictions and controls. They are not 1,422 independent trials.', '']
    return '\n'.join(lines)


def build(folder, check=False):
    from prose_view import render
    extractions, decisions = replay(folder)
    stats = summarize(extractions,decisions) | dict(boundary=review_days(extractions))
    def encode(obj):
        return json.dumps(obj, indent=2, ensure_ascii=False, allow_nan=False)+'\n'
    files = {'metrics.json':encode(stats), 'extractions.json':encode(extractions),
             'decisions.json':encode(decisions), 'REPORT.md':report(stats),
             'review.html':render(extractions,decisions)}
    for name, text in files.items():
        dest = folder/name
        if check:
            require(dest.read_bytes()==text.encode(), f'{name} is stale')
        else:
            dest.write_text(text)
    print(f'Checked {len(extractions)} extractions and {len(decisions)} source decisions.')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--folder', type=Path, default=run.OUT)
    parser.add_argument('--check', action='store_true')
    args = parser.parse_args()
    build(args.folder,args.check)
