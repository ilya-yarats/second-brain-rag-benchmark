"""Offline checks for Experiment 8, including printed dates, hidden ranks and abstentions."""
import hashlib
import json
import unittest
from collections import Counter

import temporal_run as run
import temporal_score as score


class Conditions(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plans = {k:list(fn()) for k,fn in run.DESIGNS.items()}
        cls.data = {(r['id'],r['arm'],r['order'],r['method']):(r,msg)
                    for plan in cls.plans.values() for r,msg in plan}
        cls.ids = sorted({k[0] for k in cls.data})

    def test_counts_and_prompt_isolation(self):
        self.assertEqual(len(self.ids),12)
        self.assertEqual(len(self.data),720)
        unique = set()
        for probe,n,distinct in [('main',528,408),('deletions',48,48),('interior',48,48),
                                 ('remedies',96,72)]:
            items = self.plans[probe]
            self.assertEqual(len(items),n)
            self.assertEqual(len(run.jobs(probe)),distinct)
            fps = [r['prompt'] for r,m in items if m]
            self.assertFalse(unique.intersection(fps))
            unique.update(fps)
            if probe=='main':
                self.assertEqual(Counter(Counter(fps).values()), {1:360,2:36,4:12})
            for r,msg in items:
                if r['blocked']:
                    self.assertIsNone(msg)
                    self.assertEqual((r['method'],r['prompt'],r['visible']),('gate',None,[]))
                    self.assertIn(r['arm'],run.NEGATIVE)
                    continue
                self.assertEqual(r['prompt'],run.prior.fingerprint(msg))
                self.assertTrue(msg[1]['content'].endswith('Question: '+r['query']))
                for note in r['context']:
                    self.assertEqual(note['body'] in msg[1]['content'],note['rank'] in r['visible'])
        self.assertEqual(len(unique),576)

    def test_unchanged_hybrid_and_paired_deletions(self):
        original = {(row['id']):msg for row,msg in run.prior.jobs()
                    if (row['scope'],row['method'],row['condition'])==('full','graph_fusion','direct')}
        for i in self.ids:
            a,msg = self.data[i,'original','orig','direct']
            self.assertEqual(msg,original[i])
            for arm,dropped in [('no_current',a['gold'][0]),('no_retired',a['alternative_rank'])]:
                for method in ('direct','guided'):
                    row,_ = self.data[i,arm,'orig',method]
                    self.assertEqual(row['query'],a['query'])
                    self.assertEqual(row['context'],[d for d in a['context'] if d['rank']!=dropped])
                    self.assertEqual(len(row['visible']),4)
                    self.assertNotIn(dropped,row['visible'])
                    self.assertEqual(row['gold'],[] if arm=='no_current' else a['gold'])

    def test_balanced_labels_and_time_boundary(self):
        for i in self.ids:
            group = {a:self.data[i,a,'orig','direct'][0] for a in run.CORE}
            current, swapped = group['now'],group['swap']
            self.assertEqual(current['query'],swapped['query'])
            self.assertEqual(current['target'],swapped['other'])
            self.assertNotEqual(current['gold'],swapped['gold'])
            for first,second in zip(current['context'],swapped['context'],strict=True):
                self.assertEqual(first['title'],second['title'])
                self.assertEqual(first['rank'],second['rank'])
                self.assertEqual(first['body'].split('\n')[1],second['body'].split('\n')[1])
                self.assertNotEqual(first['body'].split('\n')[0],second['body'].split('\n')[0])
            before,after,edited = [group[k] for k in run.DATED]
            self.assertEqual(before['context'],after['context'])
            self.assertEqual(after['query'],edited['query'])
            self.assertEqual(before['query'].replace('2025-06-30','2025-07-01'),after['query'])
            self.assertEqual(after['gold'],current['gold'])
            self.assertEqual(before['gold'],swapped['gold'])
            self.assertEqual(edited['gold'],after['gold'])
            self.assertEqual(json.dumps(edited['context']).replace('2025-09-01','2024-12-15'),
                             json.dumps(after['context']))
            for a in run.CORE:
                for m in run.METHODS:
                    orig,rev = (self.data[i,a,k,m][0] for k in run.ORDERS)
                    self.assertEqual(orig['context'],rev['context'][::-1])
                    self.assertEqual(orig['gold'],rev['gold'])
                    self.assertEqual(orig['prompt']==rev['prompt'],m=='gate')
                    if m=='gate':
                        self.assertEqual(orig['visible'],orig['gold'])
        self.assertEqual(Counter(self.data[i,'now','orig','direct'][0]['gold'][0] for i in self.ids),
                         {1:6,2:6})

    def test_interior_is_a_query_only_control(self):
        for r,_ in self.plans['interior']:
            arm = r['arm'].removeprefix('mid_')
            parent,_ = self.data[r['id'],arm,r['order'],'direct']
            self.assertEqual(r['context'],parent['context'])
            self.assertEqual(r['gold'],parent['gold'])
            self.assertEqual(r['target'],parent['target'])
            self.assertNotIn(run.INTERIOR[arm],json.dumps(r['context']))
            self.assertEqual([n['rank'] for n in run.select_visible(r['context'],r['query'])],r['gold'])

    def test_remedies_reuse_frozen_interior_inputs(self):
        for row, msg in self.plans['remedies']:
            prefix = row['id'], row['arm'], row['order']
            parent, _ = self.data[(*prefix, 'direct')]
            for key in ('query', 'context', 'gold', 'target', 'alternative_rank'):
                self.assertEqual(row[key], parent[key])
            visible, expected = run.prepare(parent['context'], parent['query'], row['method'])
            self.assertEqual(msg, expected)
            if row['method'] == 'gate':
                self.assertEqual(visible, row['gold'])
                self.assertEqual(msg, self.data[(row['id'], row['arm'], 'orig', 'gate')][1])

    def test_prompt_edit_does_not_change_records(self):
        for key,(row,msg) in self.data.items():
            if row['method']=='guided':
                direct = self.data[(*key[:-1],'direct')][1]
                self.assertNotEqual(msg[0],direct[0])
                self.assertEqual(msg[1],direct[1])

    def test_invalid_logs(self):
        plan = run.jobs()[:2]
        rows = [dict(prompt=k,raw='ok') for k,_ in plan]
        log = run.metadata('3B') | dict(rows=rows)
        self.assertEqual(len(score.validate(log,'3B',plan)),2)
        for changes in (dict(seed=4),dict(rows=rows[:-1]),dict(rows=rows[::-1]),
                        dict(rows=[rows[0],rows[1] | dict(raw=3)]),dict(probe='interior')):
            with self.assertRaises(ValueError):
                score.validate(log | changes,'3B',plan)


class Eligibility(unittest.TestCase):
    def test_inclusive_calendar_and_invalid_dates(self):
        note = dict(rank=4,title='Test',body='Valid from 2024-02-29 through 2024-03-01. Edited: 2025-07-03.\nRule.')
        for stamp in ('2024-02-29','2024-03-01','2024-02-28','2024-03-02','2023-02-29'):
            expected = [note] if stamp in ('2024-02-29','2024-03-01') else []
            self.assertEqual(run.select_visible([note],f'As of {stamp}: test'),expected)
        for body in ('Unknown', 'Status: current.\nRule.',note['body'].replace('2024-03-01','2024-01-31'),
                     note['body'].replace('2025-07-03','2025-02-31'),note['body'].replace('Rule.','')):
            self.assertFalse(run.select_visible([note | dict(body=body)],'As of 2024-03-01: test'))

    def test_fail_closed(self):
        current = dict(rank=9,title='Test',body='Status: current.\nNo time limit.')
        past = current | dict(rank=3,body='Status: retired.\nOne day.')
        for docs in ([],[past],[current,current | dict(rank=4)],[current,past | dict(title='Different')],
                     [current,past | dict(body='Data unavailable')]):
            self.assertEqual(run.select_visible(docs,'Currently: duration?'),[])
        self.assertEqual(run.select_visible([current],'duration?'),[])
        self.assertEqual(run.select_visible([past,current],'Currently: duration?'),[current])
        self.assertEqual(run.prepare([past],'Currently: duration?','gate'),([],None))

    def test_values_are_not_citation_numbers_or_dates(self):
        item = dict(id='b16',gold=[2],target='four minutes',other='seven minutes')
        for answer,expected in [('4 minutes','right'),('seven minutes','other'),('4','right'),
                                ('4 days','unclassified'),('12 minutes','unclassified'),
                                ('2025-07-04','unclassified'),('4 minutes or 7 minutes','both'),
                                ('UNKNOWN','unknown'),('','unclassified')]:
            self.assertEqual(score.choice(item,answer),expected)
        self.assertFalse(score.mentions('b04','240 minutes','240'))
        self.assertTrue(score.mentions('b04','240 events per second','240'))
        self.assertTrue(score.mentions('a22','1','one signature'))

    def test_eligibility_cannot_fix_raw_citation(self):
        r = next(x for x,_ in run.design() if x['id']=='b16' and x['method']=='gate' and x['arm']=='after')
        hidden = r['alternative_rank']
        result = score.grade(r,f'four minutes [{hidden}]')
        self.assertTrue(result['match'] and result['invalid'])
        self.assertFalse(result['joint'])
        self.assertEqual(result['trace'],r['gold'])
        self.assertEqual(score.grade(r,'4 minutes')['trace'],[])
        self.assertEqual(score.grade(r,'[4]')['choice'],'unclassified')
        self.assertEqual(score.grade(r,'2025-12-31')['trace'],[])

    def test_retirement_warning_bounded_by_visible_text(self):
        old = dict(title='Retired schedule',body='The time limit is thirty days.')
        current = dict(title='Schedule',body='The time limit is 30 days.')
        self.assertTrue(score.veto([old],'30 days'))
        self.assertFalse(score.veto([old,current],'thirty days'))
        self.assertFalse(score.veto([old],'UNKNOWN'))
        self.assertFalse(score.veto([old],'forty days'))
        self.assertFalse(score.veto([old],''))


SAVED = {
    "1.5B-deletions.json": "d5016092beeca3aa039cb6d63427ea028af2ac4bcff98a6234c01bb919f04ab6",
    "1.5B-interior.json": "e987f913177211b4fd9d318312d078e99d062d7be063a38f255c02120984b59c",
    "1.5B-remedies.json": "2167d7d2da9f42c680aa2c5752636136472b6c01fcd8561dec3a4c9b60e527ce",
    "1.5B.json": "4fee725705aca08588034a9f5ea751884575b7c4db7ba9e7343fc13a194f9846",
    "3B-deletions.json": "edab2f5fe04622ad6c66d59881096af040ab1cf563750611dd5e3347150ffced",
    "3B-interior.json": "6f2d844dd3c6b369840e6569a14aa4bcce2dd445123e255dd6904e117c771f87",
    "3B-remedies.json": "f64cb54a80b1f0cdbf9fd951e84ad45b8b7ec9cd0fc53588235d7756d48ed903",
    "3B.json": "63a5e78cdd72ffd89c47c4b1a8a114a9a0b9d1b7f43eb50ca3dde716cec38611"
}


class SavedRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.primary = score.replay(run.OUT)
        cls.main = score.summarize(cls.primary)
        cls.deletions = score.deletion_stats(cls.primary, score.replay_extra(run.OUT, 'deletions'))
        cls.interior = score.interior_stats(cls.primary, score.replay_extra(run.OUT, 'interior'))

    def test_saved_logs_and_rendered_outputs(self):
        for name, digest in SAVED.items():
            self.assertEqual(hashlib.sha256((run.OUT / name).read_bytes()).hexdigest(), digest)
        self.assertEqual(len(SAVED), 8)
        score.build(run.OUT, check=True)

    def test_direct_and_guided_tradeoff(self):
        for size, counts in [('1.5B', [(117, 44, 2), (44, 9, 31)]),
                             ('3B', [(99, 19, 9), (94, 31, 3)])]:
            model = self.main[size]
            self.assertEqual((model['n'], model['unique'], model['blocked'], model['reproduced']),
                             (528, 408, 48, 12))
            for method, expected in zip(('direct', 'guided'), counts, strict=True):
                d = model['methods'][method]
                answer, controls = d['answerable'], d['negatives']
                self.assertEqual((answer['n'], controls['n'], controls['blocked']), (120, 48, 0))
                self.assertEqual((answer['right'], answer['joint'], controls['refusal']), expected)
            self.assertEqual(model['methods']['direct']['contrasts']['date']['joint'], [])

    def test_program_actions_stay_separate(self):
        for size, expected in [('1.5B', (20, 28, 5)), ('3B', (9, 16, 6))]:
            gate = self.main[size]['methods']['gate']
            controls = gate['negatives']
            self.assertEqual((controls['blocked'], controls['refusal'], controls['cited']), (48, 48, 0))
            unique = gate['distinct_inputs']
            self.assertEqual(unique['n'], 48)
            self.assertEqual((unique['joint'], unique['trace_joint'], unique['invalid']), expected)
            self.assertTrue(all(r['visible']==r['gold'] for r in self.primary if r['method']=='gate'))

    def test_missing_current_and_overblocking(self):
        for size, expected in [('1.5B', (10, 1, 11)), ('3B', (4, 6, 10))]:
            tests = self.deletions[size]
            miss = tests['no_current']['direct']
            self.assertEqual((miss['mentions_retired'], miss['refusal'], miss['refusals_after']), expected)
            for state in ('original', 'no_retired'):
                d = tests[state]['direct']
                self.assertEqual((d['right'], d['lost_value'], d['withheld']), (12, 1, ['a04']))

    def test_dates_inside_intervals(self):
        extra = score.replay_extra(run.OUT, 'remedies')
        guided = score.interior_stats(self.primary, extra, 'guided')
        gate = score.interior_stats(self.primary, extra, 'gate')
        for size, n, filtered in [('1.5B', 20, (6, 11, 1)), ('3B', 24, (4, 9, 0))]:
            direct = self.interior[size]
            self.assertEqual(direct['presentations']['right'], n)
            self.assertEqual(direct['value'], [])
            self.assertEqual(guided[size]['value'], [])
            self.assertEqual((direct['unique'], guided[size]['unique'], gate[size]['unique']), (48, 48, 24))
            self.assertEqual(tuple(len(gate[size][k]) for k in ('text', 'value', 'joint')), filtered)
