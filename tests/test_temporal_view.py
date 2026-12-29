"""Check that an offline comparison preserves the source versions and stage of refusal."""
import json
import unittest
from html.parser import HTMLParser

from temporal_view import render


def example():
    notes = [dict(rank=1, title='Grace period', body='Status: retired.\nTen days.'),
             dict(rank=2, title='Grace period', body='Status: current.\nFour days.')]
    return dict(id='b16', arm='now', order='orig', model='3B', method='direct', context=notes,
                query='How long?', gold=[2], alternative_rank=1, target='four days', other='ten days',
                visible=[1, 2], raw='Four days [1]', refs=[1], choice='right', blocked=False,
                match=True, exact=False, joint=False, refusal=False)


def data(html):
    return json.loads(html.split('id="data">')[1].split('</script>')[0])


class TemporalViewTests(unittest.TestCase):
    def test_methods_share_the_same_preselection_input(self):
        a = example()
        guided = dict(a, method='guided', raw='4 [2]', refs=[2], match=False, exact=True)
        gate = dict(a, method='gate', visible=[2], raw='Four days [2]', refs=[2], exact=True, joint=True)
        reverse = dict(a, order='reverse', context=a['context'][::-1], visible=[2, 1])
        rows = [a, guided, gate, reverse, dict(a, model='1.5B')]
        html = render(rows)
        self.assertEqual(html, render(rows))
        first, second, small = data(html)
        self.assertEqual(first['context'], a['context'])
        self.assertEqual(second['context'], reverse['context'])
        self.assertEqual(small['model'], '1.5B')
        out = first['methods']
        self.assertTrue(out['direct']['match'])
        self.assertFalse(out['direct']['joint'])
        self.assertTrue(out['guided']['exact'])
        self.assertFalse(out['guided']['match'])
        self.assertEqual(out['gate']['visible'], [2])
        self.assertEqual(out['gate']['raw'], gate['raw'])

    def test_program_refusal_separate_from_reader(self):
        a = dict(example(), arm='retired', raw='UNKNOWN', gold=[], target='UNKNOWN', other='',
                 refs=[], match=True, exact=True, joint=True, refusal=True, choice='unknown',
                 context=example()['context'][:1], visible=[1])
        result = data(render([a, dict(a, method='gate', blocked=True, visible=[])]))[0]['methods']
        self.assertFalse(result['direct']['blocked'])
        self.assertTrue(result['gate']['blocked'])
        self.assertEqual(result['gate']['visible'], [])

    def test_source_removal_preserves_ranks_and_retired_version(self):
        a = example()
        old, new = a['context']
        others = [dict(rank=k, title='Other', body='An unrelated detail.') for k in (3, 4, 5)]
        missing = dict(a, arm='no_current', context=[old, *others], gold=[], target='UNKNOWN',
                       visible=[1, 3, 4, 5], match=False, choice='unclassified')
        current = dict(a, arm='no_retired', context=[new, *others], alternative_rank=None,
                       visible=[2, 3, 4, 5])
        first, second = data(render([missing, current]))
        self.assertEqual(first['gold'], [])
        self.assertEqual(first['alternative_rank'], 1)
        self.assertEqual(second['gold'], [2])
        self.assertIsNone(second['alternative_rank'])
        self.assertEqual(second['methods']['direct']['visible'], [2, 3, 4, 5])
        self.assertEqual(second['methods']['direct']['refs'], [1])

    def test_interior_dates_preserve_both_orders_and_separate_answer_keys(self):
        a = example()
        notes = [dict(rank=1, title='Grace period', body='Valid through 2025-06-30. Ten days.'),
                 dict(rank=2, title='Grace period', body='Valid from 2025-07-01. Four days.')]
        march = dict(a, arm='mid_before', query='As of 2025-03-17: How long?', context=notes,
                     gold=[1], alternative_rank=2, target='ten days', other='four days',
                     match=False, choice='other', exact=True)
        october = dict(a, arm='mid_after', query='As of 2025-10-17: How long?', context=notes)
        groups = data(render([dict(row, order=order, context=ctx, visible=[n['rank'] for n in ctx])
                              for row in (march, october)
                              for order, ctx in [('orig', notes), ('reverse', notes[::-1])]]))
        self.assertEqual([r['gold'] for r in groups], [[1], [1], [2], [2]])
        self.assertEqual([r['query'] for r in groups], [march['query']]*2 + [october['query']]*2)
        self.assertEqual([r['context'] for r in groups], [notes, notes[::-1]]*2)
        self.assertTrue(all(list(r['methods']) == ['direct'] for r in groups))

    def test_reject_invalid_input(self):
        a = example()
        for rows in ([], [a, a], [a, dict(a, method='guided', target='five')],
                     [dict(a, method='gate', visible=[], blocked=True)], [dict(a, visible=[1, 3])],
                     [dict(a, visible=[2, 1])], [dict(a, gold=[3])], [dict(a, blocked=True)]):
            with self.assertRaises(ValueError):
                render(rows)

    def test_text_and_replies_are_inert(self):
        a = example()
        marker = '</ScRiPt><img src="x" onerror=alert(1)><script>'
        a['context'][0]['body'] = marker
        page = render([dict(a, raw=marker, query=marker)])
        tags = []
        p = HTMLParser()
        p.handle_starttag = lambda tag, attrs: tags.append(tag)
        p.feed(page)
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn('innerHTML', page)
        self.assertIn("default-src 'none'", page)
        self.assertEqual(data(page)[0]['methods']['direct']['raw'], marker)
        self.assertEqual(data(page)[0]['context'][0]['body'], marker)
