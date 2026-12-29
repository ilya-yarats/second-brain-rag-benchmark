"""Offline regression tests for evidence edits, missing ranks and paired scoring."""
import copy
import hashlib
import json
import unittest
from collections import Counter

import bridge_run as run
import bridge_score as score
import citation_run
from benchmark import normalize
from example_run import contains


class Design(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = list(run.design())
        cls.plan = list(run.jobs())
        cls.group = {(r['scope'], r['id'], r['method'], r['style'], r['arm']): r for r in cls.rows}

    def test_denominators_and_prompts(self):
        self.assertEqual(len(self.group), 295)
        self.assertEqual(Counter(r['scope'] for r in self.rows), dict(original=90, focus=13, control=192))
        self.assertEqual(len(set(row['prompt'] for row, _ in self.plan)), 295)
        for item, (spec, messages) in zip(self.rows, self.plan, strict=True):
            self.assertEqual(set(spec), {'id', 'scope', 'method', 'style', 'arm', 'prompt'})
            self.assertEqual(spec['prompt'], citation_run.fingerprint(messages))
            self.assertEqual(messages, run.messages(item['context'], item['query'], item['style']))
            self.assertEqual(messages[-1]['content'].split('Question: ')[-1], item['query'])
        self.assertEqual(len(run.CONTROL) * len(run.LIMITS), citation_run.BATCH)

    def test_original_and_reference_contexts_are_exact(self):
        stored = {(r['scope'], r['id'], r['method']): msg for r, msg in citation_run.jobs()
                  if r['condition'] == 'direct'}
        for r, (_, msg) in zip(self.rows, self.plan, strict=True):
            if r['scope'] == 'control' or r['arm'] != 'base':
                continue
            scope = 'full' if r['scope'] == 'original' else 'diagnostic'
            self.assertEqual(msg, stored[scope, r['id'], r['method']])
        for method in run.frozen.METHODS:
            missing = [r for r in self.rows if r['scope'] == 'original'
                       and r['method'] == method and r['id'] == 'a23']
            self.assertEqual([r['arm'] for r in missing], ['base'])
            self.assertEqual(missing[0]['gold'], [])
            self.assertEqual(missing[0]['target'], 'UNKNOWN')

    def test_a17_minimal_change_and_unsourced_ranks(self):
        def get(arm):
            return self.group['focus', 'a17', 'graph_fusion', 'direct', arm]
        base, edit = get('base'), get('link')
        self.assertEqual(base['target'], 'copper binder')
        self.assertEqual(edit['target'], 'slate binder')
        self.assertEqual(base['gold'], [1, 3])
        self.assertEqual(base['context'][1], edit['context'][1])
        self.assertEqual(base['context'][0]['body'].replace('Veil', 'Glass'), edit['context'][0]['body'])
        self.assertEqual([base['context'][1]], get('no_first')['context'])
        self.assertEqual([base['context'][0]], get('no_second')['context'])

    def test_deletions_preserve_surviving_ranks_and_content(self):
        for key, item in self.group.items():
            if item['arm'] not in run.DROPS:
                continue
            base = self.group[(*key[:-1], 'base')]
            first, second = base['gold']
            self.assertEqual(item['target'], 'UNKNOWN')
            self.assertFalse(item['gold'])
            if item['arm'] == 'no_link':
                self.assertEqual(len(base['context']), len(item['context']))
                for before, after in zip(base['context'], item['context'], strict=True):
                    if before['rank'] == first:
                        old, new = (run.frozen.sentences(v) for v in (before, after))
                        self.assertEqual(len(old), len(new) + 1)
                        self.assertEqual([s for s in old if s in new], new)
                        self.assertEqual(before | dict(body=after['body']), after)
                    else:
                        self.assertEqual(before, after)
            else:
                gone = first if item['arm'] == 'no_first' else second
                self.assertEqual(item['context'], [n for n in base['context'] if n['rank'] != gone])

    def test_crossover_exactly_two_choices_and_isolated_edits(self):
        edits = json.loads(run.EDITS.read_text())
        top = 0
        for i, edit in edits.items():
            controls = {a: self.group['control', i, 'constructed', 'direct', a] for a in run.CONTROL}
            ctx = {a: {n['rank']: n for n in v['context']} for a, v in controls.items()}
            keys = edit['keys']
            answers = [controls['base']['target'], edit['alternate']]
            first, second = controls['base']['gold']
            self.assertEqual(len(ctx['base']), 5)
            top += answers[0] in ctx['base'][second]['body'].split('. ')[0]
            for arm in run.CONTROL:
                structured = self.group['control', i, 'constructed', 'roles', arm]
                self.assertEqual(controls[arm] | dict(style='roles'), structured)
            for arm, indices in zip(run.PRIMARY, [(0, 0), (1, 1), (0, 1), (1, 0)], strict=True):
                goal = controls[arm]
                term, expected = keys[indices[0]], answers[indices[1]]
                self.assertEqual((goal['key'], goal['target']), (term, expected))
                self.assertEqual(goal['gold'], [first, second])
                mapping = ctx[arm][second]['body'].split('. ')
                self.assertEqual(len(mapping), 2)
                self.assertEqual(sum(contains(s, term) and contains(s, expected) for s in mapping), 1)
                for token in keys + answers:
                    ranks = {n for n, d in ctx[arm].items() if contains(d['title']+' '+d['body'], token)}
                    self.assertEqual(ranks, {first, second} if token == term else {second})
                    self.assertFalse(contains(goal['query'], token))
            for arm, expected in [('link', {first}), ('map', {second}), ('both', {first, second}),
                                  ('sham', {first})]:
                self.assertEqual({k for k in ctx['base'] if ctx['base'][k] != ctx[arm][k]}, expected)
            self.assertEqual(ctx['link'][first], ctx['both'][first])
            self.assertEqual(ctx['map'][second], ctx['both'][second])
            self.assertEqual(ctx['base'][first]['body'].replace('Tuesday', 'Wednesday'),
                             ctx['sham'][first]['body'])
            self.assertEqual(ctx['base'][first]['body'].replace(keys[0], keys[1]),
                             ctx['link'][first]['body'])
        self.assertEqual(top, 6)

    def test_log_validation(self):
        plan = self.plan[:3]
        log = run.metadata('3B') | dict(rows=[r | dict(raw='OK') for r, _ in plan])
        score.validate(log, '3B', plan)
        for key, v in [('method', 'other'), ('prompt', 'wrong'), ('raw', None), ('arm', 'both')]:
            bad = copy.deepcopy(log)
            bad['rows'][0][key] = v
            with self.assertRaises(ValueError):
                score.validate(bad, '3B', plan)
        for bad in (dict(log, seed=8), dict(log, rows=log['rows'][1:]), dict(log, rows=log['rows'][::-1])):
            with self.assertRaises(ValueError):
                score.validate(bad, '3B', plan)


class Scoring(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = {(r['style'], r['arm']): r for r in run.design()
                    if r['scope'] == 'control' and r['id'] == 'a17'}
        cls.obj = dict(link='Veil', link_source=2, answer='copper binder', fact_source=1)

    def test_id_validity_and_clean_abstention(self):
        missing = self.rows['direct', 'no_first']
        self.assertTrue(score.evaluate(missing, 'UNKNOWN')['match'])
        self.assertFalse(score.evaluate(missing, 'UNKNOWN [1]')['match'])
        self.assertTrue(score.evaluate(missing, 'Copper binder [2]')['invalid'])
        self.assertFalse(score.evaluate(missing, 'Copper binder [1]')['invalid'])
        self.assertFalse(score.evaluate(missing, '[1]')['match'])
        self.assertFalse(score.evaluate(missing, 'copper binder [2]')['joint'])

    def test_span_alone_can_confirm_wrong_branch(self):
        r = score.evaluate(self.rows['direct', 'link'], 'copper binder [1] [2]')
        self.assertTrue(r['span'] and r['exact'])
        self.assertFalse(r['match'] or r['joint'])
        r = score.evaluate(self.rows['direct', 'link'], 'Slate binder [1]')
        self.assertTrue(r['match'] and r['span'])
        self.assertFalse(r['joint'])

    def test_coverage_allows_extra_ranks_but_joint_does_not(self):
        row = self.rows['direct', 'base']
        for extra in ('3', '9'):
            result = score.evaluate(row, f'copper binder [1] [2] [{extra}]')
            self.assertTrue(result['match'] and result['complete'])
            self.assertFalse(result['exact'] or result['joint'])
            self.assertEqual(result['invalid'], extra == '9')

    def test_role_order_claim_and_ids(self):
        def check(**fields):
            return score.evaluate(self.rows['roles', 'base'], json.dumps(self.obj | fields))
        self.assertTrue(check()['roles_ok'])
        swapped = check(link_source=1, fact_source=2)
        self.assertTrue(swapped['joint'])
        self.assertFalse(swapped['role_ids'] or swapped['roles_ok'])
        self.assertFalse(check(link='Archive key for visibility observations')['roles_ok'])
        self.assertFalse(check(link_source=1)['exact'])
        self.assertTrue(check(fact_source=7)['invalid'])
        self.assertFalse(check(link_source=True)['valid'])
        self.assertFalse(check(fact_source='1')['valid'])
        self.assertFalse(check(answer='copper binder [1]')['valid'])
        self.assertFalse(check(extra=2)['valid'])

    def test_unwrapping_only(self):
        msg = '```json\n[' + json.dumps(self.obj) + ']\n```'
        row = self.rows['roles', 'base']
        self.assertFalse(score.evaluate(row, msg)['valid'])
        self.assertTrue(score.evaluate(row, msg, True)['roles_ok'])
        for bad in ['prefix '+msg, '[]', json.dumps([self.obj, self.obj]), '{', '',
                    '{"link":"Veil",'+json.dumps(self.obj)[1:]]:
            self.assertFalse(score.evaluate(row, bad, True)['valid'])
        self.assertTrue(score.evaluate(self.rows['roles', 'no_link'], 'UNKNOWN')['match'])

    def test_changing_a_string_is_not_enough(self):
        g = {'a17': {}}
        for arm in run.CONTROL:
            row = self.rows['direct', arm]
            answer = row['target'] if arm != 'link' else 'wrong'
            g['a17'][arm] = row | score.evaluate(row, answer)
        m = score.control(g)
        self.assertEqual(m['four'], [])
        self.assertEqual(m['edits']['link']['changed'], ['a17'])
        self.assertEqual(m['edits']['link']['both_right'], [])
        self.assertFalse(m['robust'])
        self.assertFalse(score.choice_diagnostic(g)['token_four'])

    def test_fixed_row_diagnostic_and_refusal(self):
        g = {'a17': {}}
        for arm in run.PRIMARY:
            r = self.rows['direct', arm]
            text = 'copper' if arm in ('base', 'link') else 'slate'
            g['a17'][arm] = r | score.evaluate(r, text)
        d = score.choice_diagnostic(g)
        self.assertEqual(d['token_fixed'], {'a17': 1})
        self.assertFalse(d['exact_fixed'])
        self.assertFalse(d['token_four'])
        g['a17']['base']['text'] = 'copper or slate'
        self.assertFalse(score.choice_diagnostic(g)['token_fixed'])


class SavedEvidence(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = score.replay(run.OUT)
        cls.results = score.summarize(cls.rows)

    def test_raw_logs_context_and_replay(self):
        expected = {
            '1.5B': 'dc0ac886b029ea8a492a75e0ad27845018a62a059ad1676140281689c3d736c8',
            '3B': 'ecb2cf4de7bb1c427e4ec4f47e0574e3b7702954fa4e753f1abc77ded31a344f',
        }
        self.assertEqual(len(self.rows), 590)
        for size, digest in expected.items():
            self.assertEqual(hashlib.sha256((run.OUT / f'{size}.json').read_bytes()).hexdigest(), digest)
            model = self.results[size]
            self.assertEqual(model['focus']['reproduced'], 4)
            for method in run.frozen.METHODS:
                history = model['original'][method]
                self.assertEqual((history['reproduced'], history['baseline']['n']), (12, 11))
                self.assertEqual(history['missing'], ['a23'])
        score.build(run.OUT, check=True)

    def test_primary_and_control_results(self):
        for size, four, pairs, changes, drops, scores in (
                ('1.5B', [], (3, 6), (1, 10, 0), (1, 2, 6), (16, 0, 0)),
                ('3B', ['c23'], (2, 7), (3, 9, 0), (5, 4, 8), (21, 7, 4))):
            g = self.results[size]['control']['direct']
            self.assertEqual(g['four'], four)
            self.assertEqual(self.results[size]['choice']['token_four'], four)
            self.assertEqual((g['four_joint'], g['robust']), ([], []))
            self.assertEqual((g['pair_counts']['link'], g['pair_counts']['map']), pairs)
            self.assertEqual(tuple(len(g['edits'][k]['changed']) for k in ('link', 'map', 'sham')), changes)
            self.assertEqual(tuple(len(g['drops'][k]['refused']) for k in run.DROPS), drops)
            self.assertEqual(tuple(g['core'][k] for k in ('match', 'complete', 'joint')), scores)
            self.assertEqual(g['core']['n'], 48)

    def test_step_claims_are_checked_separately(self):
        small, large = (self.results[s]['control'] for s in ('1.5B', '3B'))
        self.assertEqual(small['roles']['core']['valid'], 4)
        self.assertEqual(small['roles']['four_joint'], [])
        self.assertEqual(small['unwrapped']['four_joint'], ['b23'])
        self.assertEqual(small['unwrapped']['four_roles'], [])
        self.assertEqual(large['roles']['core']['roles_ok'], 1)
        self.assertEqual(large['roles']['four_roles'], [])
        self.assertEqual(large['roles']['core']['valid'], 32)
        rows = score.groups(self.rows, '1.5B', 'control', 'constructed', 'roles')['b23']
        for a in run.PRIMARY:
            self.assertFalse(rows[a]['valid'])
            self.assertTrue(rows[a]['unwrapped']['joint'])
            self.assertFalse(rows[a]['unwrapped']['roles_ok'])
            self.assertEqual(rows[a]['unwrapped']['link'], 'Mossrelay restore isolation')

    def test_focus_and_missing_intermediate(self):
        g = score.groups(self.rows, '1.5B', 'focus', 'graph_fusion')
        self.assertEqual(g['a17']['base']['raw'], g['a17']['link']['raw'])
        self.assertFalse(g['a17']['link']['match'])
        self.assertTrue(g['c05']['no_first']['invalid'])
        self.assertEqual(len(score.removal(g, 'no_first')['still_old']), 3)
        c = score.groups(self.rows, '3B', 'control', 'constructed')
        self.assertTrue(c['a17']['link']['exact'])
        self.assertFalse(c['a17']['link']['match'])
        self.assertTrue(all(c['c23'][a]['match'] and not c['c23'][a]['exact'] for a in run.PRIMARY))
        self.assertTrue(c['c23']['no_link']['refusal'])
        self.assertFalse(c['c23']['no_first']['refusal'])
