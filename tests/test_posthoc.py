"""Protocol checks for post-answer citation selection."""
import hashlib
import json
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

import posthoc_run as run
import posthoc_score as score


class Selection(unittest.TestCase):
    def test_title_can_connect_a_quote_but_cannot_supply_the_answer(self):
        titles = {'X': 'Bridge code', 'Y': 'Falcon station'}
        body = {'X.1': 'Use Falcon for a bent rail.', 'Y.1': 'Bring a red flag.'}
        question = 'Which flag for a bent rail?'
        self.assertEqual(run.select(question, 'Red flag', titles, body),
                         (['Y.1'], ['Y.1', 'X.1']))
        self.assertEqual(run.select(question, 'Falcon station', titles, body), ([], []))

    def test_no_accidental_substring_or_number_match(self):
        for text in ('ring', '1', '12', 'red flag', 'unknown', 'Unknown.', ' ', ''):
            self.assertEqual(run.select('Which item?', text, {'Z': 'Flags'},
                                        {'Z.1': 'Bring 112 red paper flags.'}), ([], []))

    def test_no_bonus_for_an_unconnected_note_or_a_second_sentence_in_one_note(self):
        titles = {'X': 'Faults', 'Y': 'Labels'}
        body = {'X.1': 'A broken axle gets a grey dot.', 'Y.1': 'The blue dot means stop.'}
        # Even though the question words are present, no shared term outside the query.
        self.assertEqual(run.select('Which dot for a broken axle?', 'stop', titles, body)[1],
                         ['Y.1'])
        body['Y.2'] = 'Broken axle requires blue.'
        self.assertEqual(run.select('Which dot for a broken axle?', 'stop', titles, body)[1],
                         ['Y.1'])

    def test_stable_ties_and_question_disambiguation(self):
        titles = {'Z': 'Depot', 'A': 'Dock'}
        body = {'Z.1': 'The gate is blue.', 'A.1': 'The dock gate is blue.'}
        self.assertEqual(run.select('Which gate?', 'blue', titles, body), (['Z.1'], ['Z.1']))
        self.assertEqual(run.select('Which dock gate?', 'blue', titles, body),
                         (['Z.1'], ['A.1']))

    def test_whole_reader_response_is_validated(self):
        lookup = ['A.1', 'B.1']
        for raw in ('[1] and [2]', '[1, 2]', 'UNKNOWN [1]', '', '[0]', '[01]', 'Unknown'):
            self.assertEqual(run.decode(raw, lookup), ([], 'malformed'))
        self.assertEqual(run.decode('[1] [3]', lookup), ([], 'invalid_id'))
        self.assertEqual(run.decode('UNKNOWN', lookup), ([], 'unknown'))
        self.assertEqual(run.decode(None, lookup), ([], 'skipped'))
        self.assertEqual(run.decode(' [2][1] [2] ', lookup), (lookup, 'ok'))

    def test_exploratory_number_fallback_requires_a_unique_whole_span(self):
        bodies = {'X.1': 'Set the timer to four minutes.', 'Y.1': 'Wait for forty minutes.'}
        self.assertEqual(score.numeric_fallback('4 minutes', bodies), ['X.1'])
        self.assertEqual(score.numeric_fallback('4 seconds', bodies), [])
        self.assertEqual(score.numeric_fallback('4 minutes', dict(bodies, extra='4 minutes')), [])
        for s in ('-4 minutes', '4.1 minutes', '14 minutes'):
            self.assertEqual(score.numeric_fallback('4 minutes', {'X.1': s}), [])

    def test_exact_note_is_weaker_than_exact_sentence(self):
        row = dict(gold=['Y'], key=['Y.1', 'Y.2'], answer='blue', text='Blue',
                   sentences={'Y.1': 'The dock is blue.', 'Y.2': 'It is open.'})
        result = score.score(row, ['Y.1'], 'ok', None)
        self.assertTrue(result['grounded'])
        self.assertFalse(result['sentence_joint'])
        with self.assertRaises(ValueError):
            score.score(row, ['Z.1'], 'ok', None)


class Replay(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = run.frozen()

    def test_prompt_uses_visible_data_only(self):
        for row in self.source['rows']:
            old = row['arms']['sentences']
            notes, ctx = self.source['notes'], row['context']
            visible, _ = run.pointer_run.prompt(notes, ctx, row['query'], 'sentences')
            prompt = run.prompt(notes, ctx, row['query'], old['text'])
            self.assertEqual(prompt[1]['content'],
                             visible[1]['content'] + '\nProposed answer: ' + old['text'])
            self.assertNotIn('Example formats', prompt[0]['content'])
            self.assertNotIn('[', old['text'])

    def test_labels_previous_refs_and_links_do_not_enter_selection(self):
        original = next(r for r in self.source['rows'] if r['id'] == 'a17' and
                        r['model'] == '3B' and r['method'] == 'graph_fusion')
        ctx, notes = original['context'], self.source['notes']
        new = dict(original, id='fake', gold=['X'], answer='FAKE', key=['X.1'], kind='direct')
        old = original['arms']['sentences']
        new['arms'] = dict(sentences=dict(old, raw='FAKE [2]', cited=['X'], selected=['X.1'], em=False))
        other = {k: dict(n, links=['FAKE']) for k, n in notes.items()}
        plan = dict(run.jobs(self.source, '3B'))
        outputs = {key: '[1]' for key in plan}
        a = score.evaluate(notes, original, ctx, None, outputs)
        b = score.evaluate(other, new, ctx, None, outputs)
        self.assertEqual(a['prompt'], b['prompt'])
        for arm in ('literal', 'pair', 'reader'):
            self.assertEqual(a['arms'][arm]['selected'], b['arms'][arm]['selected'])
            self.assertNotEqual(a['arms'][arm]['em'], b['arms'][arm]['em'])

    def test_reordered_changed_or_incomplete_logs_rejected(self):
        source = self.source
        size = '1.5B'
        with TemporaryDirectory() as temp:
            dest = Path(temp) / f'{size}.json'
            rows = [dict(prompt=key, raw='UNKNOWN') for key, _ in run.jobs(source, size)]
            for bad in (rows[:-1], rows[::-1], rows + rows[:1], [dict(rows[0], raw=1), *rows[1:]]):
                dest.write_text(json.dumps(run.metadata(size) | dict(rows=bad)))
                with self.assertRaises(ValueError):
                    score.predictions(dest.parent, source, size)
            dest.write_text(json.dumps(run.metadata(size) | dict(rows=rows, seed=1)))
            with self.assertRaises(ValueError):
                score.predictions(dest.parent, source, size)

    def test_alternatives_share_sources(self):
        rows = score.alternatives()
        self.assertEqual(len(rows), 96)
        for good, bad in zip(rows[::2], rows[1::2], strict=True):
            for field in ('id', 'variant', 'expected'):
                self.assertEqual(good[field], bad[field])
            self.assertNotEqual(good['text'], bad['text'])
            self.assertTrue(good['correct'])
            self.assertFalse(bad['correct'])
        self.assertEqual([sum(r['exact'] for r in rows if r['correct'] == match)
                          for match in (True, False)], [48, 40])


class SavedResults(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows, cls.controls = score.replay(run.OUT)

    def test_all_answers_and_original_grades_unchanged(self):
        old = run.frozen()['rows']
        self.assertEqual(len(self.rows), 288)
        for r, baseline in zip(self.rows, old, strict=True):
            for key in ('id', 'model', 'method', 'context', 'sentences'):
                self.assertEqual(r[key], baseline[key])
            original = baseline['arms']['sentences']
            self.assertEqual(r['text'], original['text'])
            for k, v in r['arms']['original'].items():
                self.assertEqual(v, original[k])
            for a in r['arms'].values():
                self.assertEqual(a['em'], original['em'])
                self.assertLessEqual(set(a['selected']), r['sentences'].keys())

    def test_deletions_preserve_original_order_and_proposal(self):
        index = {(r['model'], r['method'], r['id']): r for r in self.rows}
        expected = {(*k, note) for k, r in index.items() if len(r['gold']) == 2 and
                    set(r['gold']) <= set(r['context']) for note in r['gold']}
        self.assertEqual(len(expected), 88)
        for r in self.controls:
            k = (r['model'], r['method'], r['id'])
            expected.remove((*k, r['dropped']))
            self.assertEqual(r['context'], [v for v in index[k]['context'] if v != r['dropped']])
            self.assertEqual(r['text'], index[k]['text'])
            self.assertNotIn(r['dropped'], r['titles'])
            self.assertTrue(all(r['dropped'] not in a['cited'] for a in r['arms'].values()))
        self.assertFalse(expected)

    def test_skips_and_deduplication(self):
        for size, total in [('1.5B', 148), ('3B', 158)]:
            keys = set()
            for r in self.rows + self.controls:
                if r['model'] != size:
                    continue
                if run.eligible(r['text']):
                    self.assertIsNotNone(r['arms']['reader']['raw'])
                    keys.add(r['prompt'])
                else:
                    self.assertNotIn('prompt', r)
                    for arm in ('pair', 'literal', 'reader'):
                        self.assertEqual(r['arms'][arm]['status'], 'skipped')
                        self.assertEqual(r['arms'][arm]['selected'], [])
            self.assertEqual(len(keys), total)

    def test_main_result_and_counterexamples(self):
        group = [r for r in self.rows if r['method'] == 'graph_fusion' and r['model'] == '3B']
        index = {r['id']: r for r in group}
        self.assertEqual(sum(bool(r['arms']['original']['grounded']) for r in group), 18)
        self.assertEqual(sum(bool(r['arms']['pair']['grounded']) for r in group), 28)
        self.assertEqual(sum(bool(r['arms']['pair']['sentence_joint']) for r in group), 25)
        self.assertEqual(sum(bool(r['arms']['pair']['sentence_joint']) for r in group
                             if len(r['gold']) == 2), 8)
        self.assertFalse(index['a08']['arms']['pair']['em'])
        self.assertEqual(index['a08']['arms']['pair']['selected'], ['A09.2'])
        self.assertFalse(index['c24']['arms']['pair']['selected'])
        self.assertFalse(index['c24']['arms']['pair']['abstain'])
        self.assertTrue(index['a17']['arms']['pair']['sentence_joint'])
        self.assertFalse(index['a17']['arms']['original']['grounded'])

    def test_secondary_number_audit_keeps_the_strict_metric_separate(self):
        primary, _, small, _ = score.sensitivity(self.rows)
        self.assertEqual(primary['answer'], 36)
        self.assertEqual(primary['joint']['original'], 26)
        self.assertEqual(primary['joint']['pair'], 28)
        self.assertEqual(primary['fallback_joint'], 36)
        self.assertEqual(primary['fallback_strict'], 28)
        self.assertEqual(len(primary['additions']), 11)
        self.assertEqual(primary['fallback_exact'], 47)
        self.assertEqual(small['fallback_unsupported'], 3)

    def test_raw_generation_files_are_pinned(self):
        for size, pin in (
            ('1.5B', '455a2f952a449c2b1e6648cd2589a83d8bd0086d0f07abde2a15c7e97e9bbcdf'),
            ('3B', 'a7f8d1c57d72db4a98fd26e24495bebd1de450137ad845b02f92d59d85e7b9a8'),
        ):
            self.assertEqual(hashlib.sha256((run.OUT / f'{size}.json').read_bytes()).hexdigest(), pin)
