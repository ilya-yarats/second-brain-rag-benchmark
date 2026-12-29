"""Paired paraphrases, masked rule decisions, and offline replay."""
import hashlib
import json
from pathlib import Path
import re
from tempfile import TemporaryDirectory
import unittest

import meaning_margin as margin
import meaning_run as run
import meaning_score as score


class Design(unittest.TestCase):
    def test_sealed_questions_and_amounts(self):
        self.assertEqual(hashlib.sha256(run.DATA.read_bytes()).hexdigest(),
                         '0ff74e40eec7194e06ff2694d91a435044c9881814bda135fdec0daaa8141eb9')
        self.assertEqual(len(run.fixture()), 16)
        for case in run.fixture():
            for field in ('keys', 'aliases'):
                for phrase in case[field]:
                    self.assertNotIn(phrase.lower(), case['query'].lower())
            first, second = case['values']
            self.assertEqual(first.split()[1:], second.split()[1:])
            self.assertNotEqual(run.amount(first), run.amount(second))
            for field in ('first', 'second', 'rewrite', 'query', 'link'):
                self.assertNotRegex(case[field], r'\d')

    def test_minimal_subject_intervention_and_order(self):
        for index, case in enumerate(run.fixture()):
            rows = list(run.trials(case, index))
            self.assertEqual(len(rows), 30)
            for a, b in zip(rows[::2], rows[1::2], strict=True):
                self.assertEqual(b, dict(a, facts=a['facts'][::-1], order='reverse'))
            for w in run.WORDS:
                group = {a['variant']: a for a in rows[::2] if a['wording'] == w}
                support, conflict = group['support'], group['conflict']
                self.assertEqual(support['facts'][0], conflict['facts'][0])
                self.assertEqual(support['facts'], group['wrong']['facts'])
                self.assertNotEqual(support['text'], group['wrong']['text'])
                for k in ('text', 'query', 'link'):
                    self.assertEqual(support[k], conflict[k])
                field = 'keys' if w == 'plain' else 'aliases'
                target = case[field][index % 2]
                other = case[field][1-index % 2]
                self.assertEqual(support['facts'][1].replace(other, target), conflict['facts'][1])
                self.assertEqual(run.amount(support['facts'][1]), run.amount(conflict['facts'][1]))
                self.assertNotEqual(run.amount(conflict['facts'][0]), run.amount(conflict['facts'][1]))

    def test_split_prompt_does_not_see_answer_amount_order_or_neighbor(self):
        for r in run.design():
            args = run.old.inputs(r)
            direct, first, second = run.prompts(*args)
            self.assertEqual(direct, run.old.prompt(*args))
            for msg, fact in zip((first, second), r['facts'], strict=True):
                visible = msg[1]['content']
                self.assertEqual(visible.count('[amount]'), 1)
                self.assertNotRegex(visible, r'\d')
                self.assertNotIn('Proposed answer:', visible)
                self.assertIn(re.sub(r'\d+', '[amount]', fact), visible)
            self.assertEqual(first, run.prompts(r['query'], 'DO NOT SHOW', r['link'],
                                                [r['facts'][0], 'Different 8 units.'])[1])
            self.assertEqual(first, run.part_prompt(r['query'], r['link'],
                                                    re.sub(r'\d+', '99', r['facts'][0])))

    def test_no_label_leak_and_deduplication(self):
        plan = run.jobs()
        self.assertEqual(len(plan), len(dict(plan)))
        self.assertEqual(len(plan), 608)
        for r in run.design():
            changed = r | dict(id='secret', expected='ignored', order='?', variant='wrong', wording='other')
            self.assertEqual(run.old.inputs(r), run.old.inputs(changed))
        self.assertTrue(all('Proposed answer:' in m[1]['content'] for _, m in plan[:480]))
        self.assertTrue(all('[amount]' in m[1]['content'] for _, m in plan[480:]))

    def test_inconsistent_or_reordered_generation_rejected(self):
        plan = run.jobs()
        size = '3B'
        items = [dict(prompt=fp, raw='S') for fp, _ in plan]
        with TemporaryDirectory() as temp:
            path = Path(temp) / '3B.json'
            for bad in (items[1:], items + items[:1], items[::-1], [dict(items[0], raw=3), *items[1:]]):
                path.write_text(json.dumps(run.metadata(size) | dict(rows=bad)))
                with self.assertRaises(ValueError):
                    score.predictions(path.parent, size, plan)
            path.write_text(json.dumps(run.metadata(size) | dict(rows=items, batch=4)))
            with self.assertRaises(ValueError):
                score.predictions(path.parent, size, plan)


class Logic(unittest.TestCase):
    def test_numbers_and_malformed_parts(self):
        for text in ('zero', '2.4 hours', '4 or 5 days', '-6 seats', '7,000 units', '0 days'):
            self.assertIsNone(run.amount(text))
        for labels in (['Y'], ['Y', 'Yes'], ['Y', '?'], ['y', 'n'], ['', 'N']):
            self.assertEqual(run.combine('4', ['4', '5'], labels), 'invalid')
        self.assertEqual(run.combine('5', ['4', '5'], ['N', ' Y\n']), 'support')
        self.assertEqual(run.combine('4', ['4', '5'], ['N', 'Y']), 'wrong')
        self.assertEqual(run.combine('4', ['4', '5'], ['Y', 'Y']), 'conflict')
        self.assertEqual(run.combine('4', ['4', '4'], ['Y', 'Y']), 'support')
        self.assertEqual(run.combine('4', ['4', '4'], ['N', 'N']), 'missing')
        self.assertEqual(run.combine('4', ['4', '5 or 7'], ['Y', 'N']), 'invalid')

    def test_perfect_applicability_solves_all_cases(self):
        for r in run.design():
            tags = ['Y' if apply else 'N' for apply in score.APPLIES[r['variant']]]
            if r['order'] == 'reverse':
                tags.reverse()
            self.assertEqual(run.combine(r['text'], r['facts'], tags), r['expected'])

    def test_approving_both_reports_can_fake_conflict_recall(self):
        groups = {}
        for r in run.design():
            d = run.combine(r['text'], r['facts'], ['Y', 'Y'])
            key = (r['id'], r['variant'], r['wording'])
            groups.setdefault(key, []).append(dict(r, decisions={'m': d}))
        stats = score.summary(groups, 'm', 'rewrite')
        self.assertEqual(stats['conflict_detected'], 16)
        self.assertEqual(stats['distractor_alarm'], 16)
        self.assertEqual(stats['paired'], 0)

    def test_threshold_uses_no_held_out_question_or_synonym(self):
        training = {(i, w, label): (4 if label else 2)
                    for i in range(16) for w in ('first', *run.WORDS) for label in (True, False)}
        self.assertEqual(margin.cutoff(training, 0), 3)
        edited = {k: -value if k[0] == 0 or k[1] in ('alias', 'rewrite') else value
                  for k, value in training.items()}
        self.assertEqual(margin.cutoff(edited, 0), 3)
        with self.assertRaises(ValueError):
            margin.cutoff(edited, 20)


class Results(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = score.replay(run.OUT)
        cls.stats, cls.changes, cls.probes = score.summarize(cls.rows)
        cls.scores = margin.margins(run.OUT)
        cls.audit = margin.audit(cls.rows, cls.scores)

    def test_complete_balanced_comparisons(self):
        self.assertEqual(len(self.rows), 480)
        self.assertEqual(len({r['direct'] for r in self.rows}), 480)
        self.assertEqual(len({k for r in self.rows for k in r['parts']}), 128)
        for name in score.METHODS:
            for w in run.WORDS:
                d = self.stats[name][w]
                self.assertEqual(d['total'], 80)
                self.assertEqual(d['retained'] + d['missed'], 32)
                self.assertEqual(d['blocked'] + d['false'], 48)
                self.assertEqual(sum(sum(m.values()) for m in d['matrix'].values()), 160)
                self.assertLessEqual(d['paired'], d['conflict_detected'])
                self.assertLessEqual(d['paired'], 16 - d['distractor_alarm'])
                self.assertEqual(len(set(d['passed_ids'])), d['paired'])
                if name.startswith('parts'):
                    self.assertEqual(d['flips'], 0)

    def test_split_reuses_the_same_masked_output_after_reversal(self):
        for a, b in score.grouped(self.rows).values():
            for size in run.prior.FAMILIES:
                self.assertEqual(a['raw'][size]['parts'], b['raw'][size]['parts'][::-1])
                self.assertEqual(a['parts'], b['parts'][::-1])
        for sample in (self.rows[::-1], self.rows[:-1], self.rows + self.rows[:1]):
            with self.assertRaises(ValueError):
                score.grouped(sample)

    def test_lexical_loss_under_alias_replacement(self):
        lexical = self.stats['lexical']
        self.assertEqual([lexical[w]['paired'] for w in run.WORDS], [12, 1, 1])
        self.assertEqual(lexical['rewrite']['passed_ids'], ['s10'])
        self.assertEqual(len(self.changes['lexical']['alias']['losses']), 11)
        self.assertEqual(self.changes['lexical']['alias']['gains'], [])

    def test_changes_are_paired_per_question(self):
        for name, summary in self.stats.items():
            for a, b in zip(run.WORDS, run.WORDS[1:]):
                delta = self.changes[name][b]
                self.assertEqual(summary[b]['paired'] - summary[a]['paired'],
                                 len(delta['gains']) - len(delta['losses']))
                self.assertEqual(summary[b]['exact'] - summary[a]['exact'],
                                 delta['exact_gains'] - delta['exact_losses'])
                self.assertLessEqual(delta['exact_gains'] + delta['exact_losses'],
                                     delta['verdict_changes'])

    def test_score_cutoff_applies_per_question_not_per_presentation(self):
        self.assertEqual(len(self.audit['thresholds']), 16)
        self.assertEqual(len(self.scores), 128)
        for w in run.WORDS:
            self.assertEqual(self.audit['scores'][w]['flips'], 0)
            self.assertEqual(len(self.audit['ranking'][w]['gaps']), 16)
        # A finite-score cutoff must not get credit for ties in the ranking test.
        tied = margin.audit(self.rows, dict.fromkeys(self.scores, 1.0))
        self.assertEqual(tied['ranking']['rewrite']['tied'], 16)
        self.assertEqual(tied['ranking']['rewrite']['positive'], 0)
        self.assertEqual(tied['scores']['rewrite']['paired'], 0)

    def test_reader_diagnostics_count_false_alarms(self):
        self.assertEqual(self.stats['parts1']['rewrite']['passed_ids'], ['s03', 's05', 's16'])
        self.assertEqual(self.stats['parts1']['rewrite']['false'], 5)
        self.assertEqual(self.stats['parts1']['rewrite']['retained'], 16)
        self.assertEqual(self.stats['direct1']['rewrite']['false'], 48)
        self.assertEqual(sum(r['raw']['3B']['direct'] == 'C' for r in self.rows), 9)
        self.assertTrue(all(r['expected'] != 'conflict' for r in self.rows
                            if r['raw']['3B']['direct'] == 'C'))
        for w in run.WORDS:
            self.assertEqual(self.stats['parts3'][w]['retained'], 0)
            self.assertEqual(self.stats['parts3'][w]['false'], 0)
        self.assertTrue(all(v['relevant'] == 0 and v['unrelated'] == 16
                            for v in self.probes['3B'].values()))

    def test_recorded_outputs_have_not_changed(self):
        for name, sha in {
            '1.5B.json': '6074e2448eaf1cf9dc920418ecbd128fa56f87158f214d98547c947de8e3d6c3',
            '3B.json': 'd2eda43a78bea387b140e6b4063bd4630c9802235e44a6d699452f31765db14b',
            '3B-margins.json': '6ed8ee4e2786bb9834ff3b3c8a34f8921d7254ba776330ef1af24b3e493c8682',
        }.items():
            self.assertEqual(hashlib.sha256((run.OUT / name).read_bytes()).hexdigest(), sha)

    def test_exploratory_results_are_separate(self):
        adjusted = self.audit['scores']['rewrite']
        for metric, expected in dict(paired=5, conflict_detected=7, distractor_alarm=2,
                                     retained=19, false=6).items():
            self.assertEqual(adjusted[metric], expected)
        self.assertEqual(self.audit['ranking']['rewrite']['positive'], 11)
        self.assertEqual(self.audit['zero_vs_generated'], [])
        self.assertEqual(self.stats['parts3']['rewrite']['paired'], 0)
        for row in self.rows:
            d = margin.diagnostic(row, self.scores, self.audit['thresholds'])
            self.assertEqual(d['threshold'], self.audit['thresholds'][row['id']])
            self.assertEqual(d['values'], [self.scores[key] for key in row['parts']])
            self.assertEqual(d['decision'], run.combine(row['text'], row['facts'], d['choices']))
