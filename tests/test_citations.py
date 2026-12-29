"""Check the generation plan, scoring contract and replay without loading model weights."""
import copy
import json
import unittest
from collections import Counter
from unittest.mock import patch

import citation_run as run
import citation_score as score
import models
import passage_run as frozen
import reader


class CitationTests(unittest.TestCase):
    ctx = ['A', 'X', 'B']
    case = dict(id='b23', answer='90 minutes', gold=['A', 'B'])
    refs = {'A': ['Use the thistle rule.'], 'B': ['Wait 90 minutes.']}
    bodies = {'A': 'Use the thistle rule. Another policy applies.',
              'X': 'Wait seven minutes.', 'B': 'Wait 90 minutes.'}

    def result(self, raw, mode='json_set', visible=(1, 2, 3), case=None):
        return score.evaluate(case or self.case, self.ctx, visible, mode, raw, self.bodies, self.refs)

    def test_text_and_set_are_independent(self):
        extra = self.result('{"answer":"90 minutes","sources":[1,2,3]}')
        self.assertTrue(extra['em'] and extra['citation_complete'])
        self.assertFalse(extra['citations'] or extra['grounded'])
        wrong = self.result('{"answer":"15 minutes","sources":[3,1,1]}')
        self.assertTrue(wrong['citations'])
        self.assertFalse(wrong['em'] or wrong['grounded'])
        missing = self.result('{"answer":"90 minutes","sources":[]}')
        self.assertTrue(missing['em'])
        self.assertFalse(missing['citation_complete'])

    @patch.dict(score.ROLES, {'b23': ('A', 'B')})
    def test_order_distinct_from_exact_set(self):
        for raw, ordered in [('90 minutes [3] [1]', False), ('90 minutes [1] [3]', True),
                             ('90 minutes [1] [1] [3]', False)]:
            result = self.result(raw, 'ordered')
            self.assertTrue(result['grounded'])
            self.assertIs(result['role_order'], ordered)
        self.assertFalse(self.result('90 minutes [1] [5]', 'ordered')['role_order'])

    @patch.dict(score.ROLES, {'b23': ('A', 'B')})
    def test_ids_checked_against_visible_original_ranks(self):
        for raw, mode in [('90 minutes [1] [3]', 'direct'),
                          ('{"answer":"90 minutes","sources":[3,1]}', 'json_set')]:
            self.assertTrue(self.result(raw, mode, [1, 3])['grounded'])
            unseen = self.result(raw, mode, [1])
            self.assertEqual(unseen['status'], 'invalid_id')
            self.assertTrue(unseen['em'])
            self.assertFalse(unseen['citation_complete'] or unseen['grounded'])
        for rank in [0, -1, 4]:
            invalid = self.result(json.dumps(dict(answer='90 minutes', sources=[1, 3, rank])))
            self.assertEqual(invalid['status'], 'invalid_id')
            self.assertTrue(invalid['citation_complete'])
            self.assertFalse(invalid['citations'])

    def test_strict_schema_and_no_coercion(self):
        for raw in ['{}', 'null', '{"answer":"x","sources":1}', '{"answer":"x","sources":["1"]}',
                    '{"answer":"x","sources":[true]}', '{"answer":"x","sources":[1.0]}',
                    '{"answer":"90 minutes [3]","sources":[1]}', '{"answer":"","sources":[]}',
                    '{"answer":"x","sources":[],"extra":""}', '{"answer":"x","answer":"x","sources":[]}']:
            with self.subTest(raw=raw):
                r = self.result(raw)
                self.assertEqual(r['status'], 'format')
                self.assertFalse(r['em'] or r['citations'])
        for step in [{'source': 1}, {'claim': 'blank'}, {'source': 1, 'claim': ' '},
                     {'source': 1, 'claim': 'test', 'extra': 1}]:
            raw = json.dumps(dict(answer='90 minutes', steps=[step]))
            self.assertEqual(self.result(raw, 'json_steps')['status'], 'format')

    def test_unwrap_does_not_extract_or_repair(self):
        payload = '{"answer":"90 minutes","sources":[1,3]}'
        fence = chr(96) * 3
        for s in ['[' + payload + ']', fence + 'json\n' + payload + '\n' + fence,
                  fence + '\n[' + payload + ']\n' + fence]:
            self.assertFalse(self.result(s)['grounded'])
            parsed = self.result(s, 'unwrap_set')
            self.assertTrue(parsed['grounded'])
            self.assertEqual(parsed['raw'], s)
        for s in ['Text ' + payload, '[' + payload + ',' + payload + ']', '[[' + payload + ']]',
                  payload + ' trailing text', payload[:-1], payload.replace('[1,3]', '["1","3"]')]:
            self.assertEqual(self.result(s, 'unwrap_set')['status'], 'format')

    def test_claim_validation_preserves_id_score(self):
        def steps(claim, rank=1):
            raw = json.dumps(dict(answer='90 minutes', steps=[
                dict(source=rank, claim=claim), dict(source=3, claim='Wait  90 minutes.')]))
            return self.result(raw, 'json_steps')
        self.assertTrue(steps('thistle rule')['key_pass'])
        unrelated = steps('Another policy')
        self.assertTrue(unrelated['quoted_pass'])
        self.assertFalse(unrelated['key_pass'])
        misassigned = steps('90 minutes')
        self.assertTrue(misassigned['grounded'])
        self.assertFalse(misassigned['quoted_pass'])
        self.assertFalse(steps('Thistle rule')['quoted_pass'])
        self.assertFalse(steps('thistle', 6)['steps'][0]['in_note'])
        self.assertFalse(score.span('90 minutes', '190 minutes'))

    def test_single_sentence_alignment_is_not_full_coverage(self):
        case = dict(answer='thistle', gold=['A'])
        refs = {'A': ['Use the thistle rule.', 'Another policy applies.']}
        def inspect(quote):
            raw = json.dumps(dict(answer='thistle', steps=[dict(source=1, claim=quote)]))
            return score.evaluate(case, self.ctx, [1], 'json_steps', raw, self.bodies, refs)
        fragment = inspect('thistle')
        self.assertTrue(fragment['key_pass'])
        self.assertFalse(fragment['copied_pass'])
        both = inspect(self.bodies['A'])
        self.assertTrue(both['copied_pass'])
        self.assertFalse(both['key_pass'])
        with_header = inspect('[1] Header ' + self.bodies['A'])
        self.assertTrue(with_header['coverage_pass'])
        self.assertFalse(with_header['quoted_pass'] or with_header['copied_pass'])

    def test_unknown_requires_no_citations(self):
        case = dict(answer='UNKNOWN', gold=[])
        self.assertTrue(self.result('{"answer":"UNKNOWN","steps":[]}', 'json_steps', case=case)['abstain'])
        for raw in ('{"answer":"UNKNOWN","sources":[1]}', '{"answer":"other","sources":[]}', 'UNKNOWN'):
            self.assertFalse(self.result(raw, case=case)['abstain'])

    def test_label_free_controls(self):
        docs = {n: dict(body=b) for n, b in self.bodies.items()}
        def simulate(rule, raw):
            return score.control(rule, raw, self.ctx, docs)
        for rule in score.RULES:
            for raw in ('', 'UNKNOWN', 'UNKNOWN [3]'):
                self.assertEqual(simulate(rule, raw), raw)
        self.assertEqual(simulate('rank1', '90 minutes [3]'), '90 minutes [1]')
        self.assertEqual(simulate('fill_first', '90 minutes [3]'), '90 minutes [3]')
        self.assertEqual(simulate('fill_first', '90 minutes'), '90 minutes [1]')
        self.assertEqual(simulate('fill_span', '90 minutes'), '90 minutes [3]')
        self.assertEqual(simulate('fill_span', '0 minutes'), '0 minutes')

    def test_example_overlap_checks_every_visible_title_and_body(self):
        rows = [dict(id='a01', text='12 metres', context=['A', 'X']),
                dict(id='a02', text='cobalt blue', context=['A']),
                dict(id='a03', text='12 metres', context=['A'])]
        docs = {'A': dict(title='Cobalt blue', body='112 metres'),
                'X': dict(title='Walk', body='Walk 12 metres.')}
        self.assertEqual(score.unsupported_examples(rows, docs), ['a03'])

    def test_numeric_span_requires_units_and_word_boundaries(self):
        for body, found in [('Wait 90 minutes.', True), ('Wait ninety minutes.', True),
                            ('Wait 190 minutes.', False), ('Wait 90 hours.', False),
                            ('Wait 90.0 minutes.', False), ('Wait -90 minutes.', False)]:
            self.assertIs(score.number_check('90 minutes', ['A'], {'A': dict(body=body)}), found)
        self.assertTrue(score.number_check('18 metres', ['A'], {'A': dict(body='eighteen metres')}))
        self.assertIsNone(score.number_check('90 minutes', [], {}))
        self.assertIsNone(score.number_check('no numeral', ['A'], {}))


class ReplayTests(unittest.TestCase):
    def test_input_parity_and_diagnostic_separation(self):
        docs, cases, original = frozen.frozen()
        contexts = {(r['case'], r['method']): r['context'] for r in original}
        jobs = list(run.jobs())
        self.assertEqual(len(jobs), 498)
        groups = Counter()
        for i in range(0, len(jobs), 3):
            batch = jobs[i:i+3]
            spec, messages = batch[0]
            self.assertEqual([s['condition'] for s, _ in batch], list(run.LIMITS))
            self.assertTrue(all(msg[1] == messages[1] for _, msg in batch))
            ctx = contexts[spec['id'], spec['method']]
            case = cases[spec['id']]
            self.assertEqual(spec['context'], ctx)
            groups[spec['scope'], spec['method']] += 1
            if spec['scope'] == 'full':
                self.assertEqual(messages, reader.prompt(docs, ctx, case['query']))
                self.assertEqual(spec['visible'], [1, 2, 3, 4, 5])
            else:
                self.assertEqual(case['kind'], 'bridge')
                self.assertEqual({ctx[j-1] for j in spec['visible']}, set(case['gold']))
        for method in frozen.METHODS:
            self.assertEqual(groups['full', method], 72)
            self.assertEqual(groups['diagnostic', method], 11)

    def test_ordered_prompt_is_paired_and_has_no_role_labels(self):
        standard = [(r, m) for r, m in run.jobs() if r['condition'] == 'direct']
        self.assertEqual(len(standard), 166)
        for (r, m), (extra, msg) in zip(standard, run.ordered_jobs(), strict=True):
            self.assertEqual(extra, r | dict(condition='ordered', prompt=run.fingerprint(msg)))
            self.assertEqual(m[1], msg[1])
            self.assertNotEqual(m[0], msg[0])
            self.assertEqual(msg[0]['content'], run.ORDERED_SYSTEM)
        self.assertEqual(run.LIMITS['direct'], run.ORDER_LIMITS['ordered'])

    def test_run_drift_rejected(self):
        plan = list(run.jobs())[:2]
        log = dict(run.metadata('1.5B'), rows=[dict(s, raw='UNKNOWN') for s, _ in plan])
        score.validate(log, '1.5B', plan)
        for key, value in [('context', []), ('prompt', 'wrong'), ('visible', [5]), ('raw', 42)]:
            changed = copy.deepcopy(log)
            changed['rows'][0][key] = value
            with self.assertRaises(ValueError):
                score.validate(changed, '1.5B', plan)
        for changed in [dict(log, rows=log['rows'][:1]), dict(log, temperature=1)]:
            with self.assertRaises(ValueError):
                score.validate(changed, '1.5B', plan)

    def test_frozen_controls_and_numeric_counterexamples(self):
        docs, questions, original = frozen.frozen()
        for method, joint in [('bm25', [14, 16, 18, 20]), ('graph_fusion', [16, 18, 20, 21])]:
            records = [r for r in original if r['method'] == method]
            for rule, expected in zip(('direct', *score.RULES), joint, strict=True):
                passes = 0
                for r in records:
                    case = questions[r['case']]
                    ctx, raw = r['context'], r['output']
                    output = raw if rule == 'direct' else score.control(rule, raw, ctx, docs)
                    result = score.evaluate(case, ctx, [1, 2, 3, 4, 5], rule, output, {}, {})
                    self.assertEqual(result['text'], reader.parse(raw, ctx)[0])
                    if case['kind'] == 'bridge':
                        self.assertFalse(result['grounded'])
                    if rule == 'direct' and case['id'] in ('b23', 'a24'):
                        found = score.number_check(result['text'], result['cited'], docs)
                        self.assertIs(found, case['id'] == 'a24' or method == 'bm25')
                        self.assertFalse(result['grounded'] or result['abstain'])
                    passes += int(bool(result['grounded']))
                self.assertEqual(passes, expected)

    def test_larger_model_opt_in(self):
        for options, expected in [([], ('dense', 'reader')), (['--readers-only'], ('reader', 'reader3'))]:
            with patch('sys.argv', ['models.py', '--models', 'models', '--check-only', *options]), \
                    patch.object(models, 'prepare') as prepare:
                models.main()
                self.assertEqual(prepare.call_args.args[1:], (expected, True))

    def test_recorded_answers_and_diagnostic_boundaries(self):
        docs, rows, changes = score.replay(run.OUT)
        self.assertEqual(changes, {'bm25': [], 'graph_fusion': []})
        self.assertEqual(Counter(r['scope'] for r in rows), {'full': 2304, 'diagnostic': 264})
        index = {(r['scope'], r['method'], r['model'], r['condition'], r['id']): r for r in rows}
        self.assertEqual(len(index), len(rows))
        for (scope, method, model, mode, i), r in index.items():
            if scope == 'diagnostic':
                self.assertEqual(r['kind'], 'bridge')
                self.assertTrue(set(r['gold']) <= set(r['context']))
            if mode in score.UNWRAP:
                original = index[scope, method, model, score.UNWRAP[mode], i]
                self.assertEqual(r['raw'], original['raw'])
                if original['status'] != 'format':
                    self.assertEqual(r, original | dict(condition=mode))
        for method, i in [('graph_fusion', 'b17'), ('bm25', 'c11')]:
            r = index['full', method, '3B', 'json_steps', i]
            self.assertTrue(r['grounded'])
            self.assertFalse(r['quoted_pass'])
            self.assertEqual([s['in_note'] for s in r['steps']], [False, False])
        b23 = index['full', 'graph_fusion', '1.5B', 'unwrap_steps', 'b23']
        self.assertTrue(b23['em'] and b23['number_found'] and b23['steps'][0]['in_note'])
        self.assertEqual(b23['cited'], ['B19'])
        self.assertFalse(b23['citation_complete'])
        self.assertEqual(set(docs), {k for r in rows for k in r['context']})

    def test_rebuild_citation_artifacts(self):
        score.build(run.OUT, check=True)

    def test_trace_hashes(self):
        recorded = {
            '1.5B.json': 'aeaafeff81a9025f5295a25100307d6c878cc74d2c787123a66ca514453a1813',
            '3B.json': 'a9093fe4f21f4a9c39f06aa69799e42208bfb9867dc5df4bc8c9c9c2045e56c8',
            '1.5B-ordered.json': '73f7a840ee0f06b0cff8836f8978d4edb227d32d24332572ecd2f3e92e4318e3',
            '3B-ordered.json': 'bc230e7cc75d1ebea787a81609793d151b1e8a3018c789992de8e3103a2279d7',
        }
        for filename, sha in recorded.items():
            self.assertEqual(frozen.digest(run.OUT / filename), sha)
