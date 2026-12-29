"""Offline checks for the paired rule-order experiment."""
import hashlib
import json
import unittest
from collections import Counter

import order_run as run
import order_score as score
from example_run import contains


class Design(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = list(run.design())
        cls.index = {(r['id'], r['arm'], r['method'], r['order']): (r, msg) for r, msg in cls.inputs}

    def test_counts_and_deduplication(self):
        self.assertEqual(len(self.inputs), 468)
        self.assertEqual(len(self.index), 468)
        self.assertEqual(len(run.jobs()), 360)
        counts = Counter(r['prompt'] for r, _ in self.inputs)
        self.assertEqual(Counter(counts.values()), {1: 252, 2: 108})
        for r, msg in self.inputs:
            self.assertEqual(r['prompt'], run.prior.fingerprint(msg))
            self.assertEqual({m['role'] for m in msg}, {'user', 'system'})
            self.assertEqual(msg[-1]['content'].split('Question: ')[-1], r['query'])
            self.assertEqual(msg[-1]['content'].count('Question: '), 1 + (r['method']=='repeat'))

    def test_reversal_is_an_involution(self):
        for (i, a, m, o), (r, msg) in self.index.items():
            if o != 'orig':
                continue
            if a == 'no_second':
                self.assertNotIn((i, a, m, 'reverse'), self.index)
                continue
            b, other = self.index[i, a, m, 'reverse']
            for key in ('query', 'target', 'key', 'gold', 'lookup_rank'):
                self.assertEqual(r[key], b[key])
            self.assertEqual(run.reverse_rows(b['context'], r['lookup_rank']), r['context'])
            for before, after in zip(r['context'], b['context'], strict=True):
                if before['rank'] != r['lookup_rank']:
                    self.assertEqual(before, after)
                    continue
                self.assertEqual(before | dict(body=after['body']), after)
                first, second = before['body'][:-1].split('. ')
                self.assertEqual(after['body'], f'{second}. {first}.')
            self.assertEqual(msg == other, bool(r['selected']))
        with self.assertRaises(ValueError):
            run.reverse_rows([dict(rank=2, body='One sentence.')], 2)

    def test_all_old_prompts_and_repeat(self):
        prior = {(r['id'], r['arm']): msg for r, msg in run.bridge.jobs()
                 if r['scope'] == 'control' and r['style'] == 'direct' and r['arm'] in run.ARMS}
        self.assertEqual(len(prior), 84)
        for (i, a, m, o), (r, msg) in self.index.items():
            if m == 'repeat':
                original = self.index[i, a, 'direct', o][1]
                self.assertEqual(msg[0], original[0])
                self.assertEqual(msg[1]['content'], 'Question: '+r['query']+'\n\n'+original[1]['content'])
            if m == 'direct' and o == 'orig':
                self.assertEqual(msg, prior[i, a])

    def test_filter_is_scored_against_hidden_labels_after_selection(self):
        for r, msg in self.inputs:
            if r['method'] != 'filter':
                continue
            visible = [dict(rank=n['rank'], body=n['body'], title=n['title']) for n in r['context']]
            self.assertEqual(run.prepare(visible, r['query'], 'filter'), (msg, r['selected'], r['selected_rank']))
            if not r['gold']:
                self.assertEqual((r['selected'], r['selected_rank']), ('', None))
                self.assertEqual(msg, self.index[r['id'],r['arm'],'direct',r['order']][1])
                continue
            self.assertEqual(r['selected_rank'], r['gold'][1])
            self.assertTrue(contains(r['selected'], r['key']) and contains(r['selected'], r['target']))
            for n in visible:
                if n['rank'] == r['selected_rank']:
                    n['body'] = r['selected']
            self.assertEqual(msg, run.bridge.messages(visible, r['query'], 'direct'))

    def test_selector_ambiguity_and_trigger_limits(self):
        rules = 'Silver birds prefer the upper branch. Golden birds prefer the lower branch.'
        link = 'Marsh census records silver birds.'
        query = 'Which branch for the marsh census?'
        self.assertEqual(run.select_rule([link, rules], query), (1, 'Silver birds prefer the upper branch.'))
        self.assertEqual(run.select_rule(['Unrelated records for golden birds.', rules, link], query)[0], 1)
        for docs in ([rules], [link], [link, rules, rules], [rules, 'Marsh census records silver and golden birds.'],
                     [rules, 'The golden sun shines.'], [rules, 'Marsh census records birds.']):
            self.assertEqual(run.select_rule(docs, query), (None, ''))
        with self.assertRaises(ValueError):
            run.prepare([], query, 'invalid')

    def test_malformed_or_reordered_logs(self):
        plan = run.jobs()[:2]
        rows = [dict(prompt=fp, raw='x') for fp, _ in plan]
        log = run.metadata('1.5B') | dict(rows=rows)
        self.assertEqual(len(score.validate(log, '1.5B', plan)), 2)
        for change in [dict(seed=42), dict(rows=rows[:-1]), dict(rows=rows[::-1]),
                       dict(rows=[rows[0], rows[1] | dict(raw=None)]), dict(rows=rows + rows[:1])]:
            with self.assertRaises(ValueError):
                score.validate(log | change, '1.5B', plan)


class Metrics(unittest.TestCase):
    def test_position_requires_exact_span(self):
        choices = ['12 workers', '28 workers']
        self.assertEqual(score.position('12 Workers!', choices), 1)
        self.assertEqual(score.position('28', choices), 0)
        self.assertEqual(score.position('28', choices, True), 2)
        for raw in ('12 or 28', 'workers', 'UNKNOWN', ''):
            self.assertEqual(score.position(raw, choices, True), 0)

    def test_gate_preserves_original_sources_and_counts_costs(self):
        def r(text, match=False, joint=False):
            return dict(text=text, gold=[1,2], match=match, joint=joint, refusal=text=='UNKNOWN')
        pairs = [(r('one', True), r('One', True, True)),
                 (r('two', True), r('three')), (r('four'), r('four')),
                 (r('a'), r('b')), (r(''), r('')), (r('UNKNOWN'), r('UNKNOWN'))]
        self.assertEqual(score.gate(pairs), dict(n=6, answered=2, correct=1, joint=0, wrong=1,
                         lost=1, suppressed=1, abstained=4, clean_original=1))

    def test_stable_error_and_citation_only_change(self):
        rows = {(r['id'],r['arm'],r['order']): r for r,_ in run.design()
                if r['method']=='direct' and r['id']=='b23'}
        for o in run.ORDERS:
            r = rows['b23','base',o]
            r.update(score.bridge_score.evaluate(r,'45 minutes [4]' if o=='orig' else '45 minutes [2]'))
        p = score.pair_record('b23', 'base', rows)
        self.assertTrue(p['neither'] and p['citations_only'] and p['stable_wrong'])
        self.assertFalse(p['changed'] or p['first_switch'] or p['last_switch'] or p['both'])
        r = rows['b23','base','orig']
        r.update(score.bridge_score.evaluate(r, '90 minutes [4]'))
        p = score.pair_record('b23','base',rows)
        self.assertTrue(p['changed'] and p['last_switch'] and p['orig_only'])
        self.assertFalse(p['target_first'])
        self.assertTrue(p['target_last'])

    def test_question_level_interval(self):
        self.assertEqual(score.interval([.25]*12), dict(delta=25, lo=25, hi=25))
        self.assertEqual(score.interval([1,-1]*6), score.interval([1,-1]*6))


class TraceAudit(unittest.TestCase):
    def test_source_trace_uses_visible_words_and_real_ranks(self):
        rules = 'Silver birds prefer the upper branch. Golden birds prefer the lower branch.'
        query = 'Which branch for the marsh census?'
        context = [dict(rank=5, body=rules), dict(rank=1, body='Marsh census records silver birds.')]
        # These notes lack all hidden fields, IDs and labels.
        for order in [context, run.reverse_rows(context, 5), context[::-1]]:
            self.assertEqual(score.source_trace(order, query, 'Upper branch.'), [1,5])
            for text in ['Silver', 'branch', 'lower branch', 'UNKNOWN', '']:
                self.assertEqual(score.source_trace(order, query, text), [])
        duplicate = context + [dict(rank=4, body=context[1]['body'])]
        self.assertEqual(score.source_trace(duplicate, query, 'upper branch'), [])
        self.assertEqual(score.source_trace(context[:1], query, 'upper branch'), [])

    def test_known_retirement_failure_is_separate_from_generation(self):
        probe = score.retirement_probe()
        self.assertEqual(probe['n'], 12)
        self.assertEqual(len(probe['fired']), 12)


class SavedRun(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = score.replay(run.OUT)
        cls.stats = score.summarize(cls.rows)

    def test_historical_and_saved_outputs(self):
        self.assertEqual(len(self.rows), 936)
        self.assertEqual(len(score.viewing_rows(self.rows, self.stats)), 576)
        for v in self.stats['models'].values():
            self.assertEqual((v['observations'], v['unique']), (468, 360))
            self.assertEqual((v['historical'], v['reproduced']), (84, 84))
        self.assertEqual(self.stats['selection'], dict(eligible=96, hit=96, right=96, missing=60,
                                                      false_triggers=0, hybrid=72, triggered=[]))
        score.build(run.OUT, check=True)

    def test_b23_switches_with_order_for_both_readers(self):
        for size, model in self.stats['models'].items():
            direct = model['methods']['direct']
            self.assertEqual(direct['fixed']['b23'], 2)
            self.assertEqual(direct['by_id']['b23']['both'], 0)
            self.assertEqual(model['methods']['filter']['by_id']['b23']['both'], 4)
            sample = [r for r in self.rows if r['model'] == size and r['id']=='b23'
                      and r['method']=='direct' and r['arm']=='base']
            self.assertEqual([r['text'] for r in sample], ['90 minutes','45 minutes'])
            self.assertEqual([r['match'] for r in sample], [True,False])

    def test_denominators_and_control(self):
        for v in self.stats['models'].values():
            d = v['methods']['direct']
            for method, g in v['methods'].items():
                self.assertEqual(sum(g[k] for k in ['both','orig_only','reverse_only','neither']),48)
                self.assertEqual(g['cells']['match'], g['target_first']+g['target_last'])
                self.assertEqual(g['cells']['n'],96)
                self.assertEqual(g['same_input'], 48 if method=='filter' else 0)
                self.assertEqual(g['stable_wrong']+g['both']+g['changed'],48)
                self.assertEqual(g['first_switch'] + g['last_switch'],
                                 sum(p['changed'] and all(p['slots']) for p in g['pairs']))
                self.assertEqual([g['drops'][k]['n'] for k in run.bridge.DROPS], [24,24,12])
                if method != 'direct':
                    self.assertEqual(g['wins']-g['losses'], g['both']-d['both'])
            self.assertEqual(v['trace']['missing'], 0)
            self.assertEqual(v['fixed_input']['random_expected'], d['cells']['match']/2)
            self.assertEqual(v['fixed_input']['filtered'],v['methods']['filter']['both'])
            self.assertEqual(v['fixed_input']['text_effect']['delta'],
                             round((v['methods']['filter']['cells']['match']-d['cells']['match'])*100/96,2))

    def test_frozen_primary_results_and_log_bytes(self):
        pins = {
            '1.5B': ('9588aafbd4b815455d53606c4ce97917626eac182fb7ffb6429cdc97a0504ade',
                     (5,4,23), (10,20), (3,10), (15,35,23)),
            '3B': ('fefa284b37f71451675679bb5125cd0891cc7fe2191a4282e03eedd8a1825452',
                   (12,2,31), (13,31), (0,17), (23,37,31)),
        }
        for size, (digest, scores, positions, switches, extra) in pins.items():
            self.assertEqual(hashlib.sha256((run.OUT / f'{size}.json').read_bytes()).hexdigest(),digest)
            model = self.stats['models'][size]
            direct = model['methods']['direct']
            self.assertEqual(tuple(model['methods'][m]['both'] for m in run.METHODS),scores)
            self.assertEqual((direct['target_first'],direct['target_last']),positions)
            self.assertEqual((direct['first_switch'],direct['last_switch']),switches)
            self.assertEqual((model['fixed_input']['alphabetical'],model['trace']['proposed'],
                              model['trace']['joint']),extra)
