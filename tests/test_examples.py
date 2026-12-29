"""Fresh questions, counterfactual prompts and interventions can be checked offline."""
import copy
import hashlib
import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch

import example_view
import example_run as run
import example_score as score
import reader


class Inputs(unittest.TestCase):
    def test_entirely_new_projects_and_single_source_keys(self):
        docs, cases = run.fixture()
        self.assertEqual((len(docs), len(cases)), (120, 192))
        for j in range(0, len(cases), 8):
            group = cases[j:j+8]
            self.assertEqual(len({tuple(q['context']) for q in group}), 1)
            self.assertEqual(len(set(group[0]['context'])), 5)
            self.assertEqual([q['kind'] for q in group], list(run.TYPES)*2)
            self.assertEqual([len(q['gold']) for q in group], [1]*4 + [0]*4)
            for q in group[:4]:
                self.assertEqual([n for n in q['context'] if q['answer'] in docs[n]['body']], q['gold'])
        self.assertEqual(run.fingerprint(json.loads(run.FIXTURE.read_text())),
                         '374a65b35b49b8897ce39652d68b61a0fe91d97ef37a8c500095451649654324')

    def test_no_label_in_prompt_or_context_selection(self):
        docs, cases = run.fixture()
        inputs = [{key: c[key] for key in ('query', 'context', 'id')} for c in cases]
        plan = list(run.jobs(docs, inputs))
        self.assertEqual(plan, list(run.jobs(docs, cases)))
        self.assertEqual(len({r['prompt'] for r, msg in plan}), 1536)
        for i, q in enumerate(cases):
            batch = plan[8*i:8*i+8]
            self.assertEqual(tuple(r['condition'] for r, msg in batch), run.ARMS)
            baseline = reader.prompt(docs, q['context'], q['query'])
            self.assertEqual(batch[0][1], baseline)
            self.assertTrue(all(messages[1] == baseline[1] for _, messages in batch))

    def test_changed_slots_and_warning(self):
        original = reader.SYSTEM
        self.assertEqual(run.system('AB'), original.replace('12 metres', '47 litres'))
        self.assertEqual(run.system('BA'), original.replace('cobalt blue', 'ivory prism'))
        self.assertEqual(run.system('B'), run.system('AB').replace('cobalt blue', 'ivory prism'))
        for arm in ('A', 'B'):
            self.assertEqual(run.system('warn_' + arm).replace(run.WARNING+'\n', ''), run.system(arm))
        self.assertEqual(run.system('unknown_only'), run.system('none')+'\nExample formats:\nUNKNOWN')
        self.assertIn('UNKNOWN with no citation.', run.system('none'))

    def test_leakage_duplicate_or_wrong_source_rejected(self):
        original = json.loads(run.FIXTURE.read_text())
        with TemporaryDirectory() as tmp, patch.object(run, 'FIXTURE', Path(tmp)/'input.json'):
            for problem in ('copy', 'source', 'duplicate'):
                changed = copy.deepcopy(original)
                if problem == 'copy':
                    changed[0]['notes'][0][1] += ' 47 litres.'
                elif problem == 'source':
                    changed[0]['known'][0][2] = 5
                else:
                    changed[0]['missing'][0] = changed[0]['known'][0][0]
                run.FIXTURE.write_text(json.dumps(changed))
                with self.assertRaises(ValueError):
                    run.fixture()

    def test_log_alignment(self):
        plan = list(run.jobs(*run.fixture()))[:8]
        log = run.metadata('1.5B') | dict(rows=[r | dict(raw='test') for r, _ in plan])
        score.validate(log, '1.5B', plan)
        for key, value in [('id', 'wrong'), ('condition', 'none'), ('prompt', ''), ('raw', None),
                           ('context', ['wrong'])]:
            changed = copy.deepcopy(log)
            changed['rows'][0][key] = value
            with self.assertRaises(ValueError):
                score.validate(changed, '1.5B', plan)
        for changed in [dict(log, seed=1), dict(log, rows=log['rows'][:-1]),
                        dict(log, rows=log['rows'][::-1]), dict(log, rows=log['rows']*2)]:
            with self.assertRaises(ValueError):
                score.validate(changed, '1.5B', plan)


class Measures(unittest.TestCase):
    docs = {'x': dict(title='Red rope', body='A spool holds 112 metres of cotton.'),
            'y': dict(title='New stock', body='The dark green twine arrived yesterday.')}
    case = dict(context=['x', 'y'], answer='dark green', gold=['y'])

    def test_boundaries_citation_removal_and_negative_control(self):
        measure = lambda raw: score.score(raw, 'A', self.case)
        match = measure('COBALT Blue! [2]')
        self.assertTrue(match['exact'] and match['contains'] and match['cited_valid'])
        self.assertFalse(match['grounded'])
        self.assertFalse(measure('112 metres [2]')['contains'])
        self.assertFalse(measure('12 metres [6]')['cited_valid'])
        self.assertFalse(measure('the 12 metres [2]')['exact'])
        self.assertTrue(measure('the 12 metres [2]')['contains'])
        self.assertTrue(measure('47 litres [1]')['inactive'])
        self.assertFalse(measure('[12] metres')['exact'])
        self.assertFalse(measure('UNKNOWN [2]')['refusal'])
        self.assertTrue(measure('UNKNOWN')['refusal'])
        self.assertTrue(measure('dark green [2]')['grounded'])
        self.assertFalse(measure('dark green [2] [1]')['grounded'])

    def test_retry_respects_actual_evidence(self):
        needed = lambda raw: score.retry_needed(raw, self.docs, self.case['context'])
        self.assertTrue(needed('12 metres [2]'))
        self.assertTrue(needed('probably cobalt blue [1]'))
        self.assertFalse(needed('112 metres [1]'))
        self.assertFalse(needed('47 litres'))
        changed = copy.deepcopy(self.docs)
        changed['x']['title'] = 'Cobalt blue'
        changed['y']['body'] += ' Each coil measures 12 metres.'
        for raw in ('12 metres [1]', 'COBALT blue [2]'):
            self.assertFalse(score.retry_needed(raw, changed, self.case['context']))

    def test_span_check_ignores_key_but_checks_cited_body_and_invalid_ids(self):
        for value in ('12 metres [1]', 'dark green [1]', 'dark green', 'dark green [2] [9]',
                      'red rope [1]', '[2]', '', 'UNKNOWN [2]'):
            self.assertEqual(score.checked(value, self.docs, self.case['context']), 'UNKNOWN')
        for value in ('dark green [2]', '112 metres [1]', 'dark green [2] [1]'):
            self.assertEqual(score.checked(value, self.docs, self.case['context']), value)

    def test_single_slot_controls_are_distinct_from_double_swap(self):
        def switches(**texts):
            return score.switches({a: dict(answer=texts.get(a, '')) for a in run.ARMS})
        cross = switches(A='cobalt blue', B='47 litres')
        self.assertFalse(any(cross.values()))
        double = switches(A='12 metres', B='47 litres')
        self.assertTrue(double['swap'])
        self.assertFalse(double['isolated'])
        isolated = switches(A='cobalt blue', BA='ivory prism', AB='cobalt blue',
                            B='ivory prism', warn_A='12 metres', warn_B='47 litres')
        self.assertTrue(isolated['word'] and isolated['isolated'] and isolated['warned'])
        self.assertFalse(isolated['number'])
        self.assertTrue(switches(BA='12 metres', B='47 litres')['number'])

    def test_guard_uses_current_phrases_and_preserves_existing_evidence(self):
        examples = run.examples('B')
        for raw in ('47 litres [1]', 'Ivory Prism [1]', '47 litres of water'):
            self.assertEqual(score.guard(raw, self.docs, self.case['context'], examples), 'UNKNOWN')
        for raw in ('12 metres [2]', '147 litres [2]', 'UNKNOWN'):
            self.assertEqual(score.guard(raw, self.docs, self.case['context'], examples), raw)
        self.assertEqual(score.guard('dark green [2]', self.docs, self.case['context'],
                                     ('dark green',)), 'dark green [2]')

    def test_note_spelling_sensitivity_is_separate(self):
        arms = {a: score.score('dark green [Note 2]', a, self.case) for a in run.ARMS}
        row = dict(self.case, id='test', arms=arms)
        result = score.diagnostics([row], self.docs)
        self.assertEqual(result['note_format']['A'], dict(affected=['test'], joint=1))
        self.assertFalse(arms['A']['grounded'])
        self.assertFalse(result['narrow_guard']['A']['joint'])
        self.assertEqual(arms['A']['raw'], 'dark green [Note 2]')

    def test_partial_marker_is_outside_primary_and_guard(self):
        arms = {a: score.score('47 metres [1]', a, self.case) for a in run.ARMS}
        row = dict(self.case, id='test', arms=arms)
        result = score.diagnostics([row], self.docs)
        self.assertEqual(result['markers_only']['B'], ['test'])
        self.assertEqual(result['markers_only']['A'], [])
        self.assertFalse(arms['B']['exact'] or arms['B']['contains'])
        self.assertEqual(result['narrow_guard']['B']['known'], [])

    def test_history_kept_outside_new_sample(self):
        for size in run.FAMILIES:
            matches = score.positive_controls(size)
            maps = [r for r in matches if r['id'] == 'c24']
            self.assertEqual({(r['arm'], r['method']) for r in maps},
                             {(a, m) for a in ('A', 'B') for m in ('bm25', 'graph_fusion')})
            self.assertFalse(any(r['known'] for r in maps))

    def test_browser_payload_is_data_only(self):
        raw = '</script><img src=x onerror=alert(1)>'
        html = example_view.render(self.docs, {'3B': [raw]}, {})
        self.assertNotIn(raw, html)
        self.assertNotIn('.innerHTML', html)
        self.assertIn("default-src 'none'", html)
        payload = json.loads(html.split('id="data">')[1].split('</script>')[0])
        self.assertEqual(payload['groups']['3B'], [raw])
        self.assertEqual(payload['prompts']['A'], reader.SYSTEM)

    def test_resampling_projects_keeps_pairs_together(self):
        cases = [dict(project=p, value=v) for p in 'abc' for v in (1, -1)]
        self.assertEqual(score.interval(cases, lambda q: q['value']), [0, 0, 0])
        with self.assertRaises(ValueError):
            score.interval(cases[:-1], lambda q: q['value'])


class Release(unittest.TestCase):
    def test_trace_bytes(self):
        expected = {'1.5B': 'e8fbae15269b75e225fc6a96a93acc2e47c202c0a98f67b129a25d77a8b37388',
                    '3B': '94ca15d651b0ed1b3d405106e58aa089abb41d6ead30623fec12414ba2d7f5de'}
        for size, digest in expected.items():
            self.assertEqual(hashlib.sha256((run.OUT / f'{size}.json').read_bytes()).hexdigest(), digest)

    def test_paired_cases_and_costs(self):
        docs, groups = score.replay(run.OUT)
        for size, expected in [('1.5B', (2, 5, 2, 65, 61, 63, 8)), ('3B', (6, 5, 4, 42, 65, 69, 30))]:
            rows = groups[size]
            a, b, switches, joint, before, after, lost = expected
            metrics = score.summarize(rows)
            self.assertEqual((metrics['n'], metrics['known']), (192, 96))
            first = metrics['arms']['A']
            self.assertEqual((len(first['exact']), len(metrics['arms']['B']['exact'])), (a, b))
            self.assertEqual(first['exact'], first['cited'])
            self.assertEqual(len(metrics['switches']['swap']), switches)
            self.assertEqual(metrics['switches']['swap'], metrics['switches']['isolated'])
            self.assertEqual((first['joint'], first['abstain']), (joint, before))
            self.assertEqual(len(metrics['arms']['span']['text_change']['losses']), lost)
            narrow = score.diagnostics(rows, docs)['narrow_guard']['A']
            self.assertEqual((narrow['echo'], narrow['joint'], narrow['abstain']), (0, joint, after))

    def test_offline_files_match_archive(self):
        score.build(run.OUT, check=True)


if __name__ == '__main__':
    unittest.main()
