"""Experiment 9. Verify the blind split, text inputs, abstentions and saved decisions offline."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import prose_run as run
import prose_rules as rules
import prose_score as score


DIGESTS = {
    "1.5B-dev.json": "581e8baa32a873ea479f0fa2b43008d83e30d4315ddaf9e6f894228be2292c5f",
    "1.5B-test.json": "681efb0534263d7714c38055ee8aa7d7e8554b6d151d908787bb70f0eabdc3c6",
    "3B-dev.json": "475dcd91c574a79ff36992d8c55c24a0f66f10146a5988c347e38f9b68d51fee",
    "3B-test.json": "715e74fb6c015d4ca70ea6c55c168bf0a0c7290fca838220039b173d2e47db21"
}


class Design(unittest.TestCase):
    def test_sealed_test_split(self):
        self.assertEqual(hashlib.sha256(run.DATA['test'].read_bytes()).hexdigest(),
                         '6cd6152fad45bfd6bd7e61239658f3444947bf87b266207f60b34d12bfc0b74c')
        dev = {k for k,_ in run.jobs('dev')}
        test = {k for k,_ in run.jobs('test')}
        self.assertEqual((len(dev), len(test), len(dev & test)), (60, 138, 0))

    def test_extractor_sees_paragraph_only(self):
        for split in run.DATA:
            items = list(run.extracts(split))
            source = {c['id']:run.ranked(c) for c in run.read(split)}
            for row, msg in items:
                n = source[row['id']][row['rank']]
                text = n['body'] if row['arm']=='plain' else run.NOISE+n['body']
                self.assertEqual(msg, [{'role':'system','content':run.EXTRACT},
                                       {'role':'user','content':text}])
                self.assertNotIn(row['question'], text)
            self.assertEqual(sum(bool(x['gold']) for x,_ in items), 48)

    def test_swapping_only_changes_presentation(self):
        jobs = list(run.selections())
        self.assertEqual(len(jobs), 78)
        source = {c['id']:run.ranked(c) for c in run.read('test')}
        self.assertEqual(sum(r['gold'] is not None and r['order']=='orig' for r,_ in jobs), 28)
        self.assertEqual(sum(r['gold']==1 and r['probe']=='early' for r,_ in jobs), 12)
        for i,(row, msg) in enumerate(jobs):
            body = msg[1]['content'].split('\n\n')
            self.assertEqual(body[:-1], [f"[{rank}] "+source[row['id']][rank]['body']
                                         for rank in row['ranks']])
            if row['order']=='reverse':
                prev, old = jobs[i-1]
                self.assertEqual(row, prev | dict(order='reverse', ranks=prev['ranks'][::-1]))
                self.assertEqual(body[-1], old[1]['content'].split('\n\n')[-1])
            if row['probe']=='edge':
                self.assertEqual(row['gold'] is not None, int(row['id'][1:])<=4)

    def test_swapped_dates_and_dropped_inputs_are_detected(self):
        name = run.filename('3B', 'test')
        original = json.loads((run.OUT/name).read_text())
        rows = original['rows']
        with TemporaryDirectory() as tmp:
            for change in [dict(split='dev'),dict(rows=rows[:-1]),dict(rows=rows[::-1]),
                           dict(rows=[rows[0] | dict(raw=[]),*rows[1:]])]:
                (Path(tmp)/name).write_text(json.dumps(original | change))
                with self.assertRaises(ValueError):
                    score.load_predictions(Path(tmp), 'test','3B')


class Periods(unittest.TestCase):
    def test_cues_ignore_unrelated_dates(self):
        text = ('The committee met on 2 January 2024. The cost applies from '
                'February 7, 2024 through March 1, 2024. Printed on March 3, 2024.')
        self.assertEqual(rules.cues(text), ['2024-02-07','2024-03-01'])
        self.assertEqual(rules.cues(run.NOISE+text), rules.cues(text))
        self.assertNotEqual(rules.first(text), rules.cues(text))

    def test_shared_calendar_and_exclusive_last_day(self):
        for text in ['From February 1 through February 29, 2024, use the ramp.',
                     'From February 1–29, 2024, use the ramp.',
                     'From 1 to 29 February 2024 inclusive, use the ramp.',
                     'On or after February 1, 2024 but before March 1, 2024, use the ramp.']:
            self.assertEqual(rules.cues(text), ['2024-02-01','2024-02-29'], text)
        for text in ['From February 1, 2023 through February 29, 2023.',
                     'From June 5, 2024 through May 1, 2024.',
                     'Starting on May 1, 2024. No end date.']:
            self.assertIsNone(rules.cues(text))

    def test_model_fallback_needs_independent_dates(self):
        good = ['2024-02-01','2024-02-29']
        text = 'The period was February 1, 2024 to February 29, 2024.'
        self.assertIsNone(rules.cues(text))
        self.assertEqual(rules.cues(text, good), good)
        self.assertIsNone(rules.cues(text, ['2024-02-01','2024-02-28']))
        self.assertIsNone(rules.cues('The draft was rejected. '+text, good))
        self.assertIsNone(rules.cues('From February 1 through February 29, 2024. '
                                      'From May 2 through May 30, 2024.',good))

    def test_period_output_and_format_are_separate(self):
        pair = ['2024-01-01', '2024-02-29']
        self.assertEqual(rules.parse_period(' to '.join(pair),strict=True), (pair,True))
        for sep in [' ', '\n', '–', ', ']:
            self.assertEqual(rules.parse_period(sep.join(pair)), (pair,True))
            self.assertEqual(rules.parse_period(sep.join(pair),strict=True), (None,False))
        for invalid in ['2023-01-01 to 2023-02-29','2024-02-01 2023-02-01','',
                        'UNKNOWN [1]', '2024-02-01 to UNKNOWN','text '+' to '.join(pair)]:
            self.assertEqual(rules.parse_period(invalid), (None,False))
        self.assertEqual(rules.parse_period('UNKNOWN'), (None,True))

    def test_ambiguous_and_incomplete_sets_fail_closed(self):
        periods = {2:['2024-01-01','2024-03-31'],1:['2024-03-31','2024-04-30']}
        self.assertEqual(rules.choose(periods,'2024-01-01'),2)
        self.assertEqual(rules.choose(periods,'2024-04-30'),1)
        self.assertIsNone(rules.choose(periods,'2024-03-31'))
        self.assertIsNone(rules.choose(periods,'2024-05-01'))
        self.assertIsNone(rules.choose(periods | {1:None},'2024-02-01'))
        for raw in ('[3]', '[1] [2]', 'UNKNOWN [2]', '1', ''):
            self.assertEqual(rules.parse_choice(raw, [1,2]), -1)
        self.assertIsNone(rules.parse_choice('UNKNOWN', [2]))
        self.assertEqual(rules.parse_choice('[2]', [2]), 2)


class Saved(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.ex, cls.choices = score.replay(run.OUT)
        cls.stats = score.summarize(cls.ex, cls.choices)

    def test_raw_digests_and_replay(self):
        for name, fingerprint in DIGESTS.items():
            self.assertEqual(hashlib.sha256((run.OUT/name).read_bytes()).hexdigest(), fingerprint)
        self.assertEqual((len(self.ex),len(self.choices)), (720,702))
        score.build(run.OUT, check=True)

    def test_test_outcomes_separate_from_development(self):
        methods = self.stats['extraction']['test']
        for m,values in zip(score.EXTRACT, [(9,0,3),(16,16,6),(13,8,1),(13,8,4),(19,18,6),(21,19,6)],
                            strict=True):
            item = methods[m]
            plain = item['plain']
            self.assertEqual((plain['exact'],item['noise']['exact'],plain['refused']), values)
            self.assertEqual(plain['exact']-len(item['lost'])+len(item['gained']), item['noise']['exact'])
            for arm in ('plain','noise'):
                self.assertEqual(sum(item[arm][k] for k in ('exact','wrong','missed','invalid')),24)
                self.assertEqual(sum(item[arm][k] for k in ('refused','invented','malformed')),6)
        self.assertEqual(methods['1.5B']['plain']['strict'], 0)
        self.assertEqual(methods['3B']['plain']['strict'], 10)

    def test_source_metrics_and_unresolved_abstentions(self):
        d = self.stats['decisions']
        for m,values in [('oracle',(28,14,12)), ('direct3',(10,0,0)), ('guard3',(23,14,10)),
                         ('3B',(23,14,9))]:
            self.assertEqual((d[m]['picked'],d[m]['refused'],len(d[m]['interior'])), values)
        self.assertEqual(d['guard3']['incomplete'],2)
        self.assertEqual(d['guard3']['wrong'],0)
        self.assertEqual(d['direct1']['invalid'],40)
        for m in score.SELECT:
            self.assertEqual(sum(d[m][k] for k in ('right','wrong','skipped','invalid')),56)
            self.assertEqual(sum(d[m][k] for k in ('abstained','unsupported','malformed')),22)

    def test_boundary_audit_can_expose_an_error_between_questions(self):
        g = score.review_days(self.ex)['guard3']
        self.assertEqual(g['extended'], [['h08/2','2027-05-13']])
        self.assertEqual(g['shortened'], [])
        self.assertTrue(all(r['correct'] for r in self.choices
                            if r['id']=='h08' and r['method']=='guard3'))
