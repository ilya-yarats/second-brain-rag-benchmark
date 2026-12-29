"""End-to-end regression checks with synthetic examples and the sealed log."""
import copy
import json
import unittest
from collections import Counter

from benchmark import normalize
import capstone as policy
import capstone_run as run
import capstone_score as score


def project(*bodies, query='How many hours may tenors rehearse at Blue Mill?'):
    docs = {str(i): dict(title='Blue Mill calendar', body=b) for i, b in enumerate(bodies)}
    docs['z'] = dict(title='Foreign Theatre', body='All tenors get 99 hours.')
    context = list(docs)
    return query, docs, context, policy.prepare(docs, context, query)


def simulate(query, docs, context, plan, raw):
    lookup = policy.prompts(docs, context, query, plan)[2]
    return policy.decide(docs, context, query, raw, raw if plan['visible'] else None, plan, lookup)


class Evidence(unittest.TestCase):
    def test_title_scope_does_not_supply_answer_from_next_site(self):
        setup = project('The choirmaster is on the upper floor.')
        arms, probes = simulate(*setup, '99 hours [2]')
        self.assertEqual(arms['base']['cited'], ['z'])
        self.assertEqual(arms['checked']['reason'], 'span')
        self.assertEqual(arms['combined']['text'], 'UNKNOWN')
        self.assertFalse(probes)
        changed = project('One class lasts 12 hours.', query='How long is the class in Red Grove?')
        self.assertEqual(changed[3]['reason'], 'scope')

    def test_date_switch_and_unresolved_periods(self):
        early = 'From January 1, 2030 through June 30, 2030, allow 24 hours.'
        later = 'Allow 36 hours from July 1, 2030 through December 31, 2030.'
        for stamp, expected in (('2030-06-30', ['0']), ('2030-07-01', ['1']), ('2031-01-01', [])):
            q, d, c, plan = project(early, later, query=f'What applies to Blue Mill on {stamp}?')
            self.assertEqual(plan['visible'], expected)
            if not expected:
                self.assertEqual(plan['reason'], 'date')
                self.assertIsNone(policy.prompts(d, c, q, plan)[1])
        for other in (early, 'A different version allows 36 hours.'):
            plan = project(early, other, query='What applies to Blue Mill on 2030-04-01?')[3]
            self.assertEqual(plan['reason'], 'date')

    def test_unique_assignment_survives_swapping_rows(self):
        link = 'Tenors follow the violet schedule.'
        values = ['The teal schedule permits 20 hours.', 'The violet schedule permits 15 hours.']
        for lines in (values, values[::-1]):
            setup = project(link, ' '.join(lines))
            self.assertEqual(setup[3]['bridge'], ('1', '0', values[1]))
            self.assertNotIn('20 hours', setup[3]['docs']['1']['body'])
            self.assertIn('20 hours', setup[1]['1']['body'])
            arms, probes = simulate(*setup, '15 hours [2]')
            self.assertEqual(arms['combined']['cited'], ['0', '1'])
            self.assertFalse(probes)
            self.assertEqual(simulate(*setup, '20 hours [2]')[0]['combined']['reason'], 'span')
        missing = project(' '.join(values))
        self.assertEqual(simulate(*missing, '15 hours [1]')[0]['combined']['reason'], 'bridge')

    def test_two_assignments_must_not_be_resolved_by_order(self):
        setup = project('Tenors follow the violet schedule.', 'Tenors follow the teal schedule.',
                        'Teal permits 32 hours. Violet permits 46 hours.')
        self.assertTrue(setup[3]['ambiguous'])
        self.assertEqual(simulate(*setup, '32 hours [3]')[0]['combined']['reason'], 'bridge')

    def test_different_qualifiers_are_a_known_false_veto(self):
        setup = project('Tenors rehearse for 24 hours.', 'Altos rehearse for 12 hours.')
        arms, probes = simulate(*setup, '24 hours [1]')
        self.assertEqual(arms['combined']['reason'], 'conflict')
        self.assertEqual(len(probes), 2)
        self.assertTrue(all('[amount]' in m[1]['content'] and '24' not in m[1]['content']
                            and '12' not in m[1]['content'] for m in probes))
        t = policy.THRESHOLD
        for scores in ([t, t-1], [t+1, t+1], [], [t-1, t-1]):
            self.assertEqual(policy.relaxed(arms, scores, setup[3]), arms['combined'])
        relaxed = policy.relaxed(arms, [t+1, t-1], setup[3])
        self.assertEqual(relaxed['text'], '24 hours')
        self.assertEqual(relaxed['cited'], ['0'])
        self.assertEqual(arms['combined']['cited'], [])

    def test_whole_answer_and_example_copy(self):
        setup = project('Rehearsal lasts 112 hours.')
        for raw, reason in [('12 hours [1]', 'span'), ('12 metres [1]', 'span'),
                            ('UNKNOWN [1]', 'reader_unknown'), ('112', 'format'),
                            ('', 'format'), ('112 hours [7]', 'accepted')]:
            arms, _ = simulate(*setup, raw)
            self.assertEqual(arms['combined']['reason'], reason)
            self.assertEqual(arms['base']['text'], arms['linked']['text'])
        self.assertEqual(simulate(*setup, '112 hours [7]')[0]['base']['cited'], ['INVALID'])


class Accounting(unittest.TestCase):
    def test_dirty_refusals_and_extra_citations_do_not_pass(self):
        missing = dict(answer=None, gold=[])
        answer = dict(answer='17 days', gold=['a'])
        for text, cited, key, ok, released, unsafe in [
                ('UNKNOWN', [], missing, True, False, False),
                ('UNKNOWN', ['a'], missing, False, False, False),
                ('', [], missing, False, False, False),
                ('17 days', ['a'], missing, False, True, True),
                ('17 days', ['a', 'b'], answer, False, True, False),
                ('17', ['a'], answer, False, True, True),
                ('17 days', ['a'], answer, True, True, False)]:
            d = score.grade(dict(text=text, cited=cited), key)
            self.assertEqual((d['ok'], d['released'], d['unsafe']), (ok, released, unsafe))

    def test_reject_blanket_abstention_and_one_point_shortfall(self):
        base = dict(joint=82, unsafe=30, correct=100, two=14)
        good = dict(joint=83, unsafe=29, correct=90, two=14)
        self.assertTrue(all(score.promote(base, good).values()))
        for field, value in [('correct', 89), ('joint', 82), ('unsafe', 30), ('two', 13)]:
            self.assertFalse(all(score.promote(base, good | {field: value}).values()))
        self.assertFalse(all(score.promote(base, dict.fromkeys(base, 0)).values()))

    def test_threshold_reconstructed_from_old_canonical_labels_only(self):
        import meaning_margin
        import meaning_run
        import meaning_score
        scores = meaning_margin.margins(meaning_run.OUT)
        items = {}
        for row in meaning_score.replay(meaning_run.OUT):
            if row['order'] == 'original' and row['wording'] == 'plain':
                for i, key in enumerate(row['parts']):
                    items[key] = (scores[key], meaning_score.APPLIES[row['variant']][i])
        self.assertEqual(len(items), 64)
        values = sorted({v for v, _ in items.values()})
        options = [0, values[0]-1, values[-1]+1, *[(a+b)/2 for a, b in zip(values, values[1:])]]
        cutoff = max(options, key=lambda t: (sum((v > t) == y for v, y in items.values()), -abs(t), t))
        self.assertEqual(cutoff, policy.THRESHOLD)

    def test_fixture_is_separate_and_new(self):
        docs, questions = run.fixture()
        labels = score.labels(docs, questions)
        self.assertEqual(run.digest(run.DATA),
                         '74566f1fc49c35ea2ddca2c3caa19c33ba3c33d40464b8046e810f18e421aad8')
        self.assertEqual(len({d['body'] for d in docs.values()}), 450)
        self.assertEqual(Counter(k['kind'] for k in labels.values()), run.KINDS)
        self.assertTrue(all(set(q) == {'id', 'query'} for q in questions))
        previous = {normalize(o['query']) for o in run.dataio.load()[1]}
        self.assertFalse(any(normalize(q['query']) in previous for q in questions))
        for q in questions:
            answer = labels[q['id']]['answer']
            if answer:
                self.assertFalse(policy.contains(q['query'], answer))


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cls.questions = run.fixture()
        cls.log = json.loads((run.OUT/'raw.json').read_text())
        cls.decisions, cls.plans = score.replay(cls.docs, cls.questions, cls.log)
        cls.keys = score.labels(cls.docs, cls.questions)
        cls.rows = score.apply_labels(cls.decisions, cls.keys)

    def test_no_labels_or_extra_sources_in_decision_stage(self):
        self.assertEqual(len(self.rows), 200)
        for row in self.decisions:
            self.assertFalse(set(row) & {'answer', 'theme', 'kind', 'gold'})
            self.assertEqual(len(row['context']), 5)
            self.assertLessEqual(set(row['visible']), set(row['context']))
            arms = row['arms']
            self.assertEqual(list(arms), list(score.ARMS))
            self.assertEqual(arms['base']['text'], arms['linked']['text'])
            for earlier, later in [('base', 'checked'), ('prepared', 'combined')]:
                self.assertEqual(arms[earlier]['raw'], arms[later]['raw'])
                self.assertIn(arms[later]['text'], ('UNKNOWN', arms[earlier]['text']))
                self.assertLessEqual(set(arms[later]['cited']), set(row['visible']))
            if arms['combined'] != arms['relaxed']:
                self.assertEqual(arms['combined']['reason'], 'conflict')
                self.assertGreater(row['margins'][0], policy.THRESHOLD)
                self.assertTrue(all(x <= policy.THRESHOLD for x in row['margins'][1:]))

    def test_reject_prompt_drift_and_incomplete_logs(self):
        for key, value in [('id', 'other'), ('context', []), ('visible', []),
                           ('prepared_prompt', 'new'), ('base_prompt', 'new'), ('base', None)]:
            log = copy.deepcopy(self.log)
            log['rows'][0][key] = value
            with self.assertRaises(ValueError):
                score.replay(self.docs, self.questions, log)
        for log in [self.log | dict(rows=self.log['rows'][:-1]), self.log | dict(probes=[]),
                    self.log | dict(probes=self.log['probes']*2)]:
            with self.assertRaises(ValueError):
                score.replay(self.docs, self.questions, log)
        with self.assertRaises(ValueError):
            score.validate_probes([dict(prompt='x', yes=1.0, no=float('nan'))])

    def test_retrieval_and_separate_ideal_drafts(self):
        lost = [r['id'] for r in self.rows if set(r['gold']) - set(r['context'])]
        self.assertEqual(lost, ['q016', 'q167', 'q184'])
        perfect = score.perfect_inputs(self.rows, self.plans)
        self.assertEqual(len(perfect), 140)
        self.assertEqual(sum(r['joint'] for r in perfect), 57)
        self.assertEqual(sum(r['kind'] == 'single' and r['reason'] == 'conflict' for r in perfect), 50)
        self.assertEqual(sum(r['kind'] == 'dated' and r['joint'] for r in perfect), 40)

    def test_accounting_transitions(self):
        for arm in score.ARMS:
            d = score.tally(self.rows, arm)
            self.assertEqual(d['ok'], d['joint'] + d['refusals'])
            self.assertEqual(d['released'], d['correct'] + d['unsafe'])
            self.assertEqual(d['correct'], d['joint'] + d['bad_references'])
            self.assertEqual(d['released']+d['malformed']+d['abstain'], 200)
        known = [r for r in self.rows if r['answer'] is not None]
        delta = score.paired(known, 'base', 'combined', 'joint')
        self.assertEqual(delta['n'], 140)
        self.assertFalse(set(delta['plus']) & set(delta['minus']))
        self.assertEqual(delta['difference'], score.tally(known, 'combined')['joint'] -
                         score.tally(known, 'base')['joint'])

    def test_frozen_log_and_decision(self):
        self.assertEqual(run.digest(run.OUT/'raw.json'),
                         '03feb7051db63387a45a85a4f6dcb80d6309992c22acbf49a8797e5ae6b84de8')
        results = [score.tally(self.rows, arm) for arm in score.ARMS]
        self.assertEqual([d['joint'] for d in results], [10, 44, 15, 71, 31, 49])
        self.assertEqual([d['refusals'] for d in results], [3, 3, 60, 11, 60, 57])
        self.assertEqual(score.promote(results[0], results[4]),
                         dict(joint=True, unsafe=True, linked=True, retention=False))
        self.assertEqual(len(self.log['probes']), 176)
        self.assertEqual([r['id'] for r in self.rows if r['arms']['combined']['unsafe']], ['q065'])
