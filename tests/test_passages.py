import json
import unittest

import passage_run as job
from passage_sensitivity import recover
import passage_score as score
import passage_view
import reader


class TestStages(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.docs, cls.cases, cls.baseline = job.frozen()
        cls.key = json.loads((job.FOLDER / 'sentences.json').read_text())
        cls.ctx = next(r['context'] for r in cls.baseline
                       if r['case'] == 'b23' and r['method'] == 'graph_fusion')
        cls.entries = job.candidates(cls.docs, cls.ctx)

    def test_all_contexts_frozen(self):
        self.assertEqual(len(self.baseline), 144)
        self.assertEqual(len(self.cases), 72)
        for r in self.baseline:
            self.assertEqual(len(set(r['context'])), 5)

    def test_key_aligned(self):
        score.check_key(self.docs, self.cases, self.key)
        self.assertEqual(sum(len(v) for v in self.key.values()), 80)
        self.assertEqual(sum(not v for v in self.key.values()), 12)
        bad = self.key | {'b23': ['B19.1']}
        with self.assertRaises(ValueError):
            score.check_key(self.docs, self.cases, bad)

    def test_strict_format(self):
        self.assertEqual(job.decode(' UNKNOWN ', self.entries), ([], 'unknown'))
        for malformed in ('', 'A', 'I suggest [A]', '[a]', '[B] UNKNOWN', '[A], [C]'):
            self.assertEqual(job.decode(malformed, self.entries), ([], 'format'))
        self.assertEqual(job.decode('[A] [Z]', self.entries), ([], 'unknown_letter'))
        self.assertEqual(job.decode('[C][A] [C]', self.entries), (['B17.1', 'B19.1'], 'selected'))

    def test_sparse_ranks_and_title(self):
        msgs = job.answer_prompt(self.docs, self.ctx, self.entries, ['B19.1'], 'Test?')
        self.assertEqual(msgs[0]['content'], reader.SYSTEM)
        self.assertEqual(msgs[1]['content'], '[2] Thistle enclave cleanup\n'
                         'The thistle enclave releases temporary volumes after a grace period of 90 minutes.'
                         '\n\nQuestion: Test?')
        self.assertEqual(reader.parse('90 minutes [2]', self.ctx)[1], {'B19'})

    def test_no_fallback(self):
        sent = []
        def fake(messages):
            sent.append(messages)
            return {'raw': 'no sentence ID', 'ms': 2}
        result = job.experiment(fake, self.docs, self.ctx, 'Test?', True)
        self.assertEqual(result['status'], 'format')
        self.assertEqual(sent[-1][1]['content'], 'Question: Test?')
        self.assertEqual(result['response']['raw'], 'no sentence ID')

    def test_no_fixed_citations_or_gold_added(self):
        question = self.cases['b23']['query']
        trace = []
        outputs = iter(['[C]', '90 minutes', '90 minutes [3]'])
        def fake(messages):
            trace.append(messages)
            return {'raw': next(outputs), 'ms': 2}
        trial = job.experiment(fake, self.docs, self.ctx, question, False)
        self.assertEqual(trial['selected'], ['B19.1'])
        self.assertNotIn('B17', trace[0][1]['content'])
        self.assertNotIn('Mossrelay restore isolation', trace[1][1]['content'])
        self.assertEqual(trial['response']['raw'], '90 minutes')
        self.assertEqual(trace[2], reader.prompt(self.docs, self.ctx, question))

    def test_permissive_parser_does_not_use_generated_text(self):
        self.assertEqual(recover('[C] invented prose [A]', self.entries), ['B17.1','B19.1'])
        self.assertEqual(recover('C', self.entries), ['B19.1'])
        self.assertEqual(recover('Missing [Z] and [A]', self.entries), [])

    def test_paired_subsets(self):
        rows = score.build_rows(job.FOLDER)
        self.assertTrue(all(r['raw0']==r['replay'] for r in rows))
        four = [r for r in rows if r['method']=='graph_fusion' and r['cohort']=='partial']
        self.assertEqual(len(four),4)
        self.assertTrue(all(r['textOracle'] and len(r['citedOracle'])==1 and
                            not r['complete'] and not r['pass1'] for r in four))
        self.assertEqual(sum(r['relaxed_ids']!=r['selected'] for r in rows),35)

    def test_score_only_visible_notes_at_original_ranks(self):
        case = dict(gold=['B'], answer='blue')
        ctx = ['A', 'B']
        hidden = score.score_answer('blue [2]', ctx, case, [])
        self.assertTrue(hidden['legacy_pass'])
        self.assertEqual(hidden['unseen'], ['B'])
        self.assertFalse(hidden['complete'] or hidden['exact'] or hidden['passed'])
        visible = score.score_answer('blue [2] [2]', ctx, case, ['B.2'])
        self.assertTrue(visible['passed'])
        self.assertEqual(visible['hits'], 1)
        extra = score.score_answer('blue [1] [2] [3]', ctx, case, ['B.2'])
        self.assertTrue(extra['complete'])
        self.assertFalse(extra['exact'] or extra['passed'])
        self.assertEqual(extra['unseen'], ['A', 'INVALID'])
        self.assertEqual((extra['hits'], len(extra['cited'])), (1, 3))
        bridge = score.score_answer('blue [1] [2]', ctx, case | dict(gold=ctx), ['B.2'])
        self.assertFalse(bridge['complete'])
        self.assertEqual(bridge['hits'], 1)

    def test_strict_and_relaxed_use_their_own_evidence(self):
        rows = score.build_rows(job.FOLDER)
        for r in rows:
            if r['id'] == 'a13':
                self.assertEqual((r['selected'], r['raw1']), ([], '[1]'))
                self.assertTrue(r['cite1'])
                self.assertFalse(r['scores']['strict']['complete'] or r['valid_cite1'])
                self.assertTrue(r['scores']['relaxed']['exact'])
                self.assertFalse(r['scores']['relaxed']['passed'])
            if r['selected'] == r['relaxed_ids']:
                self.assertEqual(r['scores']['strict'], r['scores']['relaxed'])
            if not r['gold']:
                for values in r['scores'].values():
                    self.assertIsNone(values['complete'])
                    self.assertIsNone(values['exact'])
                    self.assertEqual(values['passed'], values['legacy_pass'])
        self.assertEqual(passage_view.render(rows), (job.FOLDER / 'review.html').read_text())

    def test_visible_scorecard_and_offline_fallback(self):
        rows = score.build_rows(job.FOLDER)
        for method, primary, relaxed, fallback in [
            ('bm25', (13, 12, 8, 8), (20, 19, 10, 8), (18, 17, 11, 10)),
            ('graph_fusion', (14, 14, 7, 7), (23, 23, 12, 8), (23, 23, 15, 10)),
        ]:
            group = [r for r in rows if r['method'] == method]
            summary = score.stats(group)
            for card, expected in [(summary['visible']['strict'], primary),
                                   (summary['visible']['relaxed'], relaxed),
                                   (summary['offline_fallback'], fallback)]:
                self.assertEqual(tuple(card[k] for k in ('complete', 'exact', 'joint', 'abstain')), expected)
            self.assertEqual(summary['visible']['strict']['legacy_exact'], summary['comparison']['cite']['after'])
            for r in group:
                if r['status'] == 'unknown':
                    self.assertEqual(score.offline_fallback(r)['passed'], not r['gold'])
                else:
                    mode = 'strict' if r['status'] == 'selected' else 'direct'
                    self.assertEqual(score.offline_fallback(r), r['scores'][mode])

    def test_saved_logs(self):
        rows = score.build_rows(job.FOLDER)
        self.assertEqual(len(rows), 144)
        self.assertEqual(sum(r['oracle'] is not None for r in rows), 116)
        for method, total in [('bm25', 14), ('graph_fusion',16)]:
            group = [r for r in rows if r['method']==method]
            self.assertEqual(len(group), 72)
            self.assertEqual(sum(r['pass0'] for r in group if r['gold']), total)
            for r in group:
                self.assertEqual(r['oracle'] is not None, bool(r['gold']) and r['available'])
                if r['complete']:
                    self.assertTrue(r['available'])
                if r['supported']:
                    self.assertFalse(r['unseen'])
        self.assertEqual([r['id'] for r in rows if r['method']=='graph_fusion' and r['cohort']=='partial'],
                         ['a05','a17','c05','c11'])


if __name__ == '__main__':
    unittest.main()
