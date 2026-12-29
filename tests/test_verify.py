"""Prevent label leakage and distinguish a veto from correct conflict recognition."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import verify_run as run
import verify_score as score


class Design(unittest.TestCase):
    def test_test_fixture_is_sealed(self):
        self.assertEqual(hashlib.sha256(run.DATA.read_bytes()).hexdigest(),
                         '0b28e1e6199e477ff970ba366c06b2d33c5da865338d707043beb16a2f503b4d')
        self.assertEqual(len(run.fixture()), 20)
        self.assertEqual(len(run.jobs()), 288)

    def test_reuse_only_pairs_previously_selected(self):
        orig = json.loads((run.posthoc_run.OUT / 'alternatives.json').read_text())
        pairs = [x for x in orig if len(x['selected']) == 2]
        self.assertEqual(len(orig) - len(pairs), 8)
        self.assertEqual(sum(x['correct'] for x in pairs), 48)
        for old, row in zip(pairs, run.replay(), strict=True):
            self.assertEqual((row['id'], row['variant'], row['text']),
                             (old['id'], old['variant'], old['text']))
            self.assertEqual(row['link'], old['quotes'][1])
            self.assertIn(old['quotes'][0], row['facts'])
            self.assertEqual(row['expected'] == 'support', old['correct'])
            self.assertEqual(len(row['facts']), 2)

    def test_conditions_and_reversal(self):
        positions = {v: [] for v in ('missing', 'conflict')}
        for i, case in enumerate(run.fixture()):
            rows = list(run.trials(case, i))
            self.assertEqual(len(rows), 10)
            for a, b in zip(rows[::2], rows[1::2], strict=True):
                self.assertEqual(b, dict(a, order='reverse', facts=a['facts'][::-1]))
                self.assertTrue(any(run.contains(f, a['text']) for f in a['facts']))
                if a['variant'] in positions:
                    positions[a['variant']].append(run.contains(a['facts'][0], a['text']))
            good, wrong, conflict, missing, agree = rows[::2]
            self.assertEqual(good['facts'], wrong['facts'])
            self.assertEqual(good['facts'], missing['facts'])
            self.assertNotEqual(good['link'], missing['link'])
            self.assertNotEqual(good['text'], wrong['text'])
            self.assertEqual(good['link'], wrong['link'])
            self.assertEqual(good['link'], conflict['link'])
            for r, expected in [(good, 1), (wrong, 1), (missing, 0), (conflict, 2), (agree, 2)]:
                key, = [k for k in case['keys'] if run.contains(r['link'], k)]
                self.assertEqual(sum(run.contains(f, key) for f in r['facts']), expected)
                values = [v for v in case['values'] if any(run.contains(f, v) for f in r['facts'])]
                self.assertEqual(len(values), 1 if r is agree else 2)
        self.assertEqual([sum(v) for v in positions.values()], [10, 10])

    def test_decisions_have_no_access_to_reference_or_case_labels(self):
        for row in run.design():
            changed = row | dict(expected='bogus', id='SECRET', variant='omega', order='x',
                                 scope='y', keys=['SECRET'], gold='SECRET')
            self.assertEqual(run.inputs(row), run.inputs(changed))
            system, user = run.prompt(*run.inputs(changed))
            self.assertEqual(system['content'], run.SYSTEM)
            self.assertEqual(user['content'].splitlines(), [
                'Question: ' + row['query'], 'Proposed answer: ' + row['text'],
                'Assignment: ' + row['link'], 'Report 1: ' + row['facts'][0],
                'Report 2: ' + row['facts'][1]])

    def test_invalid_generation_fails_closed(self):
        for raw in ('Support', 'W S', 'C.', 'M (absent)', 's', 'Unknown', ''):
            self.assertEqual(run.decode(raw), 'invalid')
        self.assertEqual(run.decode(' S\n'), 'support')
        self.assertEqual(run.decode('C'), 'conflict')

    def test_reject_missing_reordered_and_altered_prompts(self):
        size = '1.5B'
        plan = run.jobs()
        rows = [dict(prompt=k, raw='S') for k, _ in plan]
        with TemporaryDirectory() as d:
            file = Path(d) / f'{size}.json'
            for bad in (rows[::-1], rows[:-1], rows + rows[:1], [dict(rows[0], raw=4), *rows[1:]]):
                file.write_text(json.dumps(run.metadata(size) | dict(rows=bad)))
                with self.assertRaises(ValueError):
                    score.predictions(file.parent, size, plan)
            file.write_text(json.dumps(run.metadata(size) | dict(rows=rows, temperature=1)))
            with self.assertRaises(ValueError):
                score.predictions(file.parent, size, plan)


class Checks(unittest.TestCase):
    def test_inapplicable_rule_and_true_conflict(self):
        query, link = 'How long is the shift?', 'The shift uses the silver roster.'
        for facts, text, expected in [
            (['Silver roster allows 30 hours.', 'Gold roster allows 40 hours.'], '30 hours', 'support'),
            (['Silver roster allows 30 hours.', 'Gold roster allows 40 hours.'], '40 hours', 'wrong'),
            (['Silver roster allows 30 hours.', 'Silver roster allows 40 hours.'], '40 hours', 'conflict'),
            (['Red roster allows 30 hours.', 'Gold roster allows 40 hours.'], '30 hours', 'missing'),
            (['Silver roster allows 30 hours.', 'Silver roster sets 30 hours.'], '30 hours', 'support'),
        ]:
            for order in (facts, facts[::-1]):
                checks, _ = run.decide(query, text, link, order)
                self.assertEqual(checks, {'span': 'support', 'lexical': expected})

    def test_literal_check_requires_whole_words(self):
        for t in ('0 hours', '3 hours', '10'):
            d, _ = run.decide('How long?', t, 'Silver roster applies.',
                              ['It is 30 hours on silver roster.', 'Gold allows 110 hours.'])
            self.assertNotEqual(d['span'], 'support')

    def test_malformed_output_does_not_count_as_diagnosis(self):
        def group(expected, *labels):
            return [dict(expected=expected, decisions={'m': v}) for v in labels]
        d = score.counts([group('conflict', 'invalid', 'conflict'),
                          group('missing', 'conflict', 'support'),
                          group('support', 'support', 'wrong')], 'm')
        self.assertEqual(d['blocked'], 1)
        self.assertEqual(d['false'], 1)
        self.assertEqual(d['conflict_detected'], 0)
        self.assertEqual(d['conflict_false_alarm'], 1)
        self.assertEqual(d['retained'], 0)
        self.assertEqual(d['invalid'], 1)
        self.assertEqual(d['flips'], 3)
        self.assertEqual(d['gate_flips'], 2)
        self.assertEqual(d['matrix']['conflict']['invalid'], 1)

    def test_review_gate_requires_two_overlapping_terms_more_or_both_spans(self):
        r = dict(text='Gate 1', facts=['Entry through Gate 1.', 'The exit is Gate 2.'],
                 decisions={'lexical': 'support', '3B': 'wrong'}, overlap=[['alpha'], []])
        self.assertFalse(score.gate(r, 'margin'))
        self.assertFalse(score.gate(r, '3B'))
        self.assertTrue(score.gate(dict(r, overlap=[['alpha', 'line'], []]), 'margin'))
        self.assertTrue(score.gate(dict(r, facts=['Gate 1', 'Gate 1']), 'margin'))
        self.assertFalse(score.gate(dict(r, decisions={'lexical': 'missing', '3B': 'support'}), '3B'))


class SavedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = score.replay(run.OUT)
        cls.stats = score.summarize(cls.rows)

    def test_all_pairs_and_confusion_totals(self):
        for scope, n, pos, presentations in [('replay', 88, 48, 88), ('test', 100, 40, 200)]:
            for d in self.stats[scope].values():
                self.assertEqual(d['total'], n)
                self.assertEqual(d['retained'] + d['missed'], pos)
                self.assertEqual(d['false'] + d['blocked'], n-pos)
                self.assertEqual(sum(sum(row.values()) for row in d['matrix'].values()), presentations)
                self.assertLessEqual(d['gate_flips'], d['flips'])
            self.assertEqual(self.stats[scope]['span']['false'], n-pos)
        self.assertEqual(len(self.rows), 288)
        self.assertEqual(len({r['prompt'] for r in self.rows}), 288)

    def test_strict_counts_and_reversal_invariance(self):
        old, new = [self.stats[k]['lexical'] for k in ('replay', 'test')]
        self.assertEqual((old['retained'], old['blocked']), (48, 40))
        self.assertEqual((new['retained'], new['blocked'], new['flips']), (39, 51, 0))
        self.assertEqual(new['conflict_detected'], 15)
        self.assertEqual(new['variants']['conflict']['blocked'], 17)
        self.assertEqual(new['variants']['missing']['false'], 6)
        self.assertEqual(new['variants']['wrong']['false'], 0)
        self.assertEqual(new['conflict_false_alarm'], 4)
        for a, b in score.groups(self.rows, 'test'):
            self.assertEqual(a['overlap'], b['overlap'][::-1])
            self.assertEqual(a['decisions']['lexical'], b['decisions']['lexical'])

    def test_additional_margin_cost(self):
        extra = score.additional(self.rows)
        self.assertEqual(extra['test']['margin'], dict(retained=25, false=0, conflict=0))
        self.assertEqual(extra['replay']['margin']['retained'], 4)
        simple = [g for g in score.groups(self.rows, 'test') if g[0]['variant'] == 'support']
        self.assertEqual(sum(all(score.gate(r, 'margin') for r in g) for g in simple), 5)

    def test_one_generic_word_can_hide_a_real_conflict(self):
        # Additional diagnostic, preserving the exact numbers and subject.
        r = next(x for x in self.rows if x['id'] == 'h09' and x['variant'] == 'conflict')
        query, text, link, facts = run.inputs(r)
        self.assertEqual(r['decisions']['lexical'], 'support')
        self.assertEqual(r['overlap'], [['28', 'av', 'class'], ['28', 'av']])
        edited = [facts[0].replace('AV 28 class', 'AV 28 category'), facts[1]]
        for order in (edited, edited[::-1]):
            verdicts, overlap = run.decide(query, text, link, order)
            self.assertEqual(verdicts['lexical'], 'conflict')
            self.assertEqual(overlap, [['28', 'av'], ['28', 'av']])

    def test_incomplete_orders_are_not_evaluable(self):
        with self.assertRaises(ValueError):
            score.groups(self.rows[:-1], 'test')
        with self.assertRaises(ValueError):
            score.groups(self.rows + self.rows[-1:], 'test')
        with self.assertRaises(ValueError):
            score.groups([*self.rows[:-1], dict(self.rows[-1], text='changed')], 'test')

    def test_log_digests(self):
        for model, digest in (
            ('1.5B', '40cc58a24e9aca8c04c18e19b77a8b6dd39daa17d6913ab3402501ed95fde4c4'),
            ('3B', '4238e0d8bf26e85284348e1e97693b3d8a4d92694071503377ee9c5233045b07'),
        ):
            self.assertEqual(hashlib.sha256((run.OUT / f'{model}.json').read_bytes()).hexdigest(), digest)

    def test_reader_veto_does_not_imply_conflict_detection(self):
        d = self.stats['test']['3B']
        self.assertEqual(d['variants']['conflict']['blocked'], 17)
        self.assertEqual(d['conflict_detected'], 0)
        self.assertEqual(d['matrix']['conflict']['conflict'], 1)
        self.assertEqual(d['variants']['support']['retained'], 0)
        self.assertEqual(d['variants']['agree']['retained'], 19)
        self.assertEqual(d['gate_flips'], 5)
        self.assertEqual(self.stats['test']['1.5B']['false'], 60)
