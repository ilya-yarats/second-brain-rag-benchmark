"""Run without a model, credentials or network."""
import copy
import re
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import citation_run
import dataio
import passage_run
import pointer_run as run
import pointer_score as score
import reader
from benchmark import normalize


class PointerInputs(unittest.TestCase):
    def test_arms_are_paired_and_only_use_source_inputs(self):
        docs, cases, saved = passage_run.frozen()
        plan = list(run.jobs())
        self.assertEqual(len(plan), 576)
        self.assertEqual(citation_run.BATCH % len(run.ARMS), 0)
        for n, item in enumerate(saved):
            group = plan[4*n:4*n+4]
            self.assertEqual(tuple(row['condition'] for row, _ in group), run.ARMS)
            ctx = item['context']
            question = cases[item['case']]['query']
            for row, msg in group:
                self.assertEqual((row['method'], row['context'], row['id']),
                                 (item['method'], ctx, item['case']))
                self.assertEqual(row['prompt'], citation_run.fingerprint(msg))
            (direct, d), (ordinary, a), (shuffled, b), (swap, s) = group
            self.assertEqual(d, reader.prompt(docs, ctx, question))
            self.assertEqual(d[1], s[1])
            self.assertEqual(direct['lookup'], [])
            self.assertEqual(swap['lookup'], [])
            self.assertEqual(s[0]['content'], reader.SYSTEM.replace('cobalt blue', 'ivory prism')
                             .replace('12 metres', '47 litres'))
            self.assertEqual(a[0], b[0])
            self.assertNotEqual(d[0], a[0])
            self.assertEqual(re.sub(r'\[\d+\]', '', a[1]['content']),
                             re.sub(r'\[\d+\]', '', b[1]['content']))
            lookup = ordinary['lookup']
            changed = shuffled['lookup']
            self.assertEqual(lookup, list(run.sentences(docs, ctx)))
            self.assertCountEqual(changed, lookup)
            self.assertTrue(all(x != y for x, y in zip(lookup, changed, strict=True)))
            for spec, messages in (group[1], group[2]):
                text = messages[1]['content']
                entries = re.findall(r'^\[(\d+)\] (.*)$', text, re.M)
                self.assertEqual(len(entries), len(lookup))
                self.assertEqual({int(number) for number, _ in entries}, set(range(1, len(lookup)+1)))
                self.assertTrue(text.endswith('Question: ' + question))
                for number, body in entries:
                    sid = spec['lookup'][int(number)-1]
                    self.assertEqual(body, run.sentences(docs, ctx)[sid][1])

    def test_answers_types_and_evidence_do_not_build_prompts(self):
        docs, cases, saved = passage_run.frozen()
        changed = {i: dict(query=c['query']) for i, c in cases.items()}
        original = list(run.jobs())
        with patch.object(passage_run, 'frozen', return_value=(docs, changed, saved)):
            self.assertEqual(list(run.jobs()), original)

    def test_demonstrations_are_absent_from_fixture(self):
        docs, cases = dataio.load()
        visible = [n[k] for n in docs.values() for k in ('title', 'body')]
        for phrase in (*run.EXAMPLES[0], *run.EXAMPLES[1]):
            self.assertFalse(any(' '+phrase+' ' in ' '+normalize(t)+' ' for t in visible))
            self.assertFalse(any(normalize(q['answer']) == phrase for q in cases))

    def test_log_drift_or_omission_fails_closed(self):
        plan = list(run.jobs())[:4]
        log = run.metadata('3B') | dict(rows=[r | dict(raw='UNKNOWN') for r, _ in plan])
        score.validate(log, '3B', plan)
        for key, value in [('lookup', []), ('context', []), ('prompt', 'x'), ('raw', None)]:
            modified = copy.deepcopy(log)
            modified['rows'][1][key] = value
            with self.assertRaises(ValueError):
                score.validate(modified, '3B', plan)
        for modified in [dict(log, rows=log['rows'][1:]), dict(log, rows=log['rows']*2),
                         dict(log, seed=42), dict(log, rows=log['rows'][::-1])]:
            with self.assertRaises(ValueError):
                score.validate(modified, '3B', plan)


class ResolveEvidence(unittest.TestCase):
    context = ['B', 'A', 'C']
    sentences = {'A.1': 'The link.', 'B.1': 'A distraction.', 'B.2': 'Wait 90 minutes.', 'C.1': 'Other.'}
    lookup = ['B.1', 'B.2', 'A.1', 'C.1']
    case = dict(answer='90 minutes', gold=['A', 'B'])
    key = ['A.1', 'B.2']

    def inspect(self, raw, lookup=None):
        selected = score.resolve(raw, self.context, self.sentences, self.lookup if lookup is None else lookup)
        return score.grade(selected, self.case, self.key)

    def test_verbatim_copies_deduplicate_and_keep_rank(self):
        r = self.inspect('90 minutes [2] [3] [2]')
        self.assertTrue(r['sentence_joint'])
        self.assertEqual(r['quotes'], [
            dict(id='A.1', note='A', body='The link.', number=3),
            dict(id='B.2', note='B', body='Wait 90 minutes.', number=2)])
        swapped = self.inspect('90 minutes [4] [1]', ['B.2', 'C.1', 'B.1', 'A.1'])
        self.assertEqual(r['selected'], swapped['selected'])
        self.assertNotEqual(r['quotes'], swapped['quotes'])

    def test_note_can_be_right_while_sentence_is_wrong(self):
        r = self.inspect('90 minutes [3] [1]')
        self.assertTrue(r['grounded'])
        self.assertFalse(r['complete_sentences'] or r['sentence_joint'])
        extra = self.inspect('90 minutes [3] [2] [1]')
        self.assertTrue(extra['grounded'] and extra['complete_sentences'])
        self.assertFalse(extra['sentence_joint'])
        other = self.inspect('90 minutes [2] [3] [4]')
        self.assertTrue(other['citation_complete'])
        self.assertFalse(other['citations'])
        wrong = self.inspect('900 minutes [3] [2]')
        self.assertTrue(wrong['exact_sentences'])
        self.assertFalse(wrong['em'] or wrong['sentence_joint'])

    def test_numeric_probe_uses_only_selected_sentences(self):
        self.assertTrue(self.inspect('90 minutes [2]')['number_found'])
        self.assertFalse(self.inspect('90 minutes [1]')['number_found'])
        self.assertFalse(self.inspect('12 metres [2]')['number_found'])
        self.assertIsNone(self.inspect('90 minutes')['number_found'])
        self.assertIsNone(self.inspect('the link [3]')['number_found'])

    def test_invalid_numbers_never_resolve_to_an_unseen_note(self):
        for ref in ['0', '5', '100']:
            r = self.inspect('90 minutes [2] [3] [' + ref + ']')
            self.assertEqual(r['status'], 'invalid_id')
            self.assertTrue(r['em'] and r['complete_sentences'])
            self.assertFalse(r['citations'] or r['exact_sentences'] or r['sentence_joint'])
            self.assertEqual(r['cited'], ['A', 'B', 'INVALID'])
            self.assertEqual(len(r['quotes']), 2)
        missing = self.inspect('90 minutes')
        self.assertEqual(missing['quotes'], [])
        self.assertTrue(missing['em'])
        self.assertFalse(missing['citations'])

    def test_unknown_needs_zero_ranks(self):
        for raw in ('UNKNOWN', 'UNKNOWN [3]', 'UNKNOWN [0]', '', '90 minutes'):
            r = score.resolve(raw, self.context, self.sentences, self.lookup)
            outcome = score.grade(r, dict(answer='UNKNOWN', gold=[]), [])
            self.assertIs(outcome['abstain'], raw == 'UNKNOWN')
            for key in ('em', 'citations', 'grounded', 'exact_sentences', 'sentence_joint'):
                self.assertIsNone(outcome[key])

    def test_direct_scores_preserve_note_ranks(self):
        r = self.inspect('90 minutes [1] [2]', [])
        self.assertTrue(r['grounded'])
        self.assertIsNone(r['exact_sentences'])
        self.assertEqual(r['selected'], [])
        self.assertFalse(r['quotes'])

    def test_stability_excludes_missing_and_invalid_pairs(self):
        changed = ['B.2', 'C.1', 'B.1', 'A.1']
        rows = []
        for i, (left, right) in enumerate([('[1]', '[3]'), ('[1]', '[1]'), ('', ''),
                                           ('[1] [99]', '[3]'), ('', '[3]')]):
            rows.append(dict(self.case, id=i, arms=dict(sentences=self.inspect(left),
                                                        relabel=self.inspect(right, changed))))
        checks = score.stability(rows)
        self.assertEqual(checks['both'], [0, 1])
        self.assertEqual(checks['same'], [0])
        self.assertEqual(checks['same_numbers_different_sentences'], [1])
        self.assertEqual(checks['invalid'], [3])
        self.assertEqual(checks['both_empty'], [2])

    def test_echo_must_follow_exact_pair_and_be_absent_from_context(self):
        rows = []
        for i, (x, y) in enumerate([('12 metres', '47 litres'), ('12 metres', 'ivory prism'),
                                     ('12 metres', '47 litres'), ('12 metres extra', '47 litres')]):
            rows.append(dict(id=i, context=['A' if i != 2 else 'B'],
                             arms=dict(direct=self.inspect(x), swap=self.inspect(y))))
        docs = {'A': dict(body='112 metres', title='No number'), 'B': dict(title='47 litres', body='Empty')}
        checks = score.examples(rows, docs)
        self.assertEqual(checks['tracked'], [0])
        self.assertEqual(checks['old_direct'], [0, 1, 2])
        self.assertEqual(checks['new_swap'], [0, 1, 3])


class ProbeTests(unittest.TestCase):
    def test_only_the_intended_parts_vary(self):
        plan = list(run.probe_jobs())
        self.assertEqual(len(plan), 40)
        old = {(x['method'], x['condition']): m for x, m in run.jobs() if x['id'] == 'c24'}
        for method in passage_run.METHODS:
            variants = [(row, msg) for row, msg in plan
                        if row['method'] == method and row['condition'] == 'factorial']
            self.assertEqual({row['id'] for row, _ in variants}, {'c24'})
            self.assertEqual({(row['first'], row['second']) for row, _ in variants},
                             {(a, b+' '+u) for a in run.EXAMPLES[0]
                              for b in ('12', '47') for u in ('metres', 'litres')})
            self.assertEqual(variants[0][1], old[method, 'direct'])
            self.assertEqual(variants[-1][1], old[method, 'swap'])
            for row, msg in variants:
                expected = reader.SYSTEM.replace('cobalt blue', row['first']).replace('12 metres', row['second'])
                self.assertEqual(msg[0]['content'], expected)
                self.assertEqual(msg[1], old[method, 'direct'][1])
        docs, questions, _ = passage_run.frozen()
        held = [(row, msg) for row, msg in plan if row['condition'] == 'no_examples']
        self.assertEqual(len(held), 24)
        for row, msg in held:
            case = questions[row['id']]
            self.assertFalse(case['gold'])
            self.assertEqual(msg[1], reader.prompt(docs, row['context'], case['query'])[1])
            self.assertNotIn('Example formats', msg[0]['content'])
            self.assertIn('output UNKNOWN with no citation.', msg[0]['content'])

    def test_probe_cannot_replace_main_run(self):
        main = list(run.jobs())
        probe = list(run.probe_jobs())
        log = run.metadata('1.5B', True) | dict(rows=[r | dict(raw='UNKNOWN') for r, _ in probe])
        score.validate(log, '1.5B', probe, probe=True)
        with self.assertRaises(ValueError):
            score.validate(log, '1.5B', main)
        log['rows'][0]['second'] = '98 cm'
        with self.assertRaises(ValueError):
            score.validate(log, '1.5B', probe, probe=True)


class RecordedExperiment(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = score.replay(run.OUT)
        cls.groups = score.summarize(cls.data)

    def test_complete_matrix_and_reference_free_exports(self):
        import benchmark
        rows = self.data['rows']
        self.assertEqual(len(rows), 288)
        self.assertEqual(len({(r['model'], r['method'], r['id']) for r in rows}), 288)
        self.assertEqual(len(self.groups), 4)
        for r in rows:
            for arm in ('direct', 'swap'):
                result = r['arms'][arm]
                old = benchmark.generation(result['raw'], r['context'], r)
                for key, value in old.items():
                    self.assertIs(result[key], bool(value))
            for arm in run.POINTERS:
                result = r['arms'][arm]
                if result['sentence_joint']:
                    self.assertTrue(result['grounded'])
                if result['exact_sentences']:
                    self.assertTrue(result['citations'])
                for item in result['quotes']:
                    self.assertIn(item['note'], r['context'])
                    self.assertEqual(item['id'], result['lookup'][item['number']-1])
                    self.assertEqual(item['body'], r['sentences'][item['id']])
                    self.assertIn(item['body'], self.data['notes'][item['note']]['body'])
            self.assertEqual('probe' in r, not r['gold'])
        exported = score.evidence(rows)
        self.assertEqual(len(exported), 576)
        for item in exported:
            self.assertEqual(set(item), {'method', 'model', 'id', 'condition', 'text', 'status', 'quotes'})

    def test_paired_counts_and_control_boundaries(self):
        for g in self.groups:
            a, b = (g['metrics'][k] for k in ('direct', 'sentences'))
            for arm in g['metrics'].values():
                self.assertEqual([arm[k]['n'] for k in ('all', 'bridge', 'single')], [60, 12, 48])
                self.assertEqual(arm['unanswerable'], 12)
                self.assertEqual(arm['all']['grounded'], arm['single']['grounded'] + arm['bridge']['grounded'])
            for group, paired in [('bridge', 'primary'), ('all', 'all_paired')]:
                d = g[paired]
                self.assertEqual(b[group]['grounded'] - a[group]['grounded'], len(d['gains'])-len(d['losses']))
                self.assertFalse(set(d['gains']) & set(d['losses']))
            extra = g['probe']
            self.assertEqual(len(extra['variants']), 8)
            self.assertTrue(all(item['match'] for item in extra['variants']))
            self.assertTrue(extra['direct_repeat'] and extra['swap_repeat'])
            self.assertEqual(extra['c24_no_examples'], 'UNKNOWN' if g['model']=='1.5B' else '[3]')
            self.assertEqual(g['replay_changes'], [])
            self.assertEqual(extra['no_examples'] - a['abstain'], len(extra['gains']) - len(extra['losses']))
            self.assertTrue(set(g['stability']['same']) <= set(g['stability']['both']))
            self.assertFalse(set(g['stability']['same']) & set(g['stability']['both_empty']))

    def test_examples_and_source_precision(self):
        rows = {(r['id'], r['method'], r['model']): r for r in self.data['rows']}
        c24 = rows['c24', 'graph_fusion', '1.5B']
        self.assertEqual(c24['arms']['direct']['raw'], '12 metres [3]')
        self.assertEqual(c24['arms']['swap']['raw'], '47 litres [3] [1]')
        a02 = rows['a02', 'graph_fusion', '3B']
        self.assertEqual(a02['arms']['direct']['text'], 'cobalt blue')
        self.assertEqual(a02['arms']['swap']['text'], 'ivory prism')
        a17 = rows['a17', 'graph_fusion', '1.5B']['arms']
        for arm, index in [('sentences', 7), ('relabel', 9)]:
            self.assertEqual(a17[arm]['selected'], ['A12.1'])
            self.assertEqual(a17[arm]['quotes'][0]['number'], index)
            self.assertTrue(a17[arm]['em'])
            self.assertFalse(a17[arm]['citation_complete'])
        b23 = rows['b23', 'graph_fusion', '3B']['arms']
        self.assertEqual(b23['sentences']['raw'], '12 metres [3]')
        self.assertEqual(b23['sentences']['selected'], ['B19.1'])
        self.assertFalse(b23['sentences']['number_found'])
        self.assertEqual(b23['relabel']['selected'], ['B18.3'])
        b17 = rows['b17', 'graph_fusion', '3B']['previous']['json_steps']
        self.assertTrue(b17['grounded'])
        self.assertFalse(b17['quoted_pass'])

    def test_rebuild_offline_on_clean_copy(self):
        from contextlib import redirect_stdout
        from io import StringIO
        from shutil import copyfile
        with TemporaryDirectory() as folder, redirect_stdout(StringIO()):
            tmp = Path(folder)
            for size in citation_run.FAMILIES:
                for probe in (False, True):
                    name = run.filename(size, probe)
                    copyfile(run.OUT / name, tmp / name)
            score.build(tmp)
            for name in ('REPORT.md', 'metrics.json', 'evidence.json', 'review.html'):
                self.assertEqual(passage_run.digest(tmp / name), passage_run.digest(run.OUT / name))
            (tmp / 'metrics.json').write_text('{}')
            with self.assertRaisesRegex(ValueError, 'Stale metrics.json'):
                score.build(tmp, check=True)

    def test_trace_hashes(self):
        recorded = {
            '1.5B.json': '5df61642071b049de67cc75c86949a0a7e9728ba4ce6dedfc5bca5025009335f',
            '1.5B-probe.json': 'ee7a37cf51490eec48132abc2d006c8ee5439ba6fa4e8ee598a2e68f2c5d4357',
            '3B.json': '8297fed39b181e365c5ddc9eb4d2da28a816340ad24f7c51518bdcd738bda87b',
            '3B-probe.json': '065333ff6ba102718488c3923d8da1994d983f8acf85a382c8752256ce4baced',
        }
        for name, digest in recorded.items():
            self.assertEqual(passage_run.digest(run.OUT / name), digest)
