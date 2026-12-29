"""The two orders must describe one question, with any filter applied before reading."""
import json
import unittest
from html.parser import HTMLParser

from order_view import render


def fixture():
    left = dict(rank=5, title='Label', body='The label is Blue.')
    right = dict(rank=2, title='Key', body='Blue means up. Red means down.')
    row = dict(id='x', model='3B', method='direct', arm='base', query='Which way?', key='Blue', slot=1,
               target='up', gold=[5, 2], selected='', raw='Up. [2]', text='Up.', refs=[2], match=True,
               exact=False, complete=False, joint=False, refusal=False)
    return [dict(row, order='orig', context=[right, left]),
            dict(row, order='reverse', slot=2, context=[dict(right, body='Red means down. Blue means up.'), left],
                 raw='up [5][2]', text='up', refs=[5, 2], exact=True, complete=True, joint=True)]


def payload(html):
    return json.loads(html.split('id="data">')[1].split('</script>')[0])


class OrderViewTests(unittest.TestCase):
    def test_pairing_preserves_scores_and_normalizes_text(self):
        a, b = fixture()
        rows = [b, a, dict(a, model='1.5B'), dict(b, model='1.5B', text='down', raw='down',
                                                  match=False, joint=False, refs=[], complete=False, exact=False)]
        page = render(rows)
        self.assertEqual(page, render(rows))
        p, q = payload(page)
        self.assertEqual(p['rules'], ['Blue means up.', 'Red means down.'])
        self.assertEqual(p['link']['rank'], 5)
        self.assertFalse(p['orig']['complete'])
        self.assertTrue(p['reverse']['joint'])
        self.assertEqual([p['orig']['slot'], p['reverse']['slot']], [1, 2])
        self.assertFalse(p['changed'])
        self.assertTrue(q['changed'])
        self.assertFalse(q['identical'])

    def test_identical_inputs_require_the_same_filtered_rule(self):
        filtered = [dict(r, method='filter', selected='Blue means up.', raw='up [2]', refs=[2],
                         complete=False, exact=False, joint=False) for r in fixture()]
        self.assertTrue(payload(render(filtered))[0]['identical'])
        with self.assertRaises(ValueError):
            render([filtered[0], dict(filtered[1], raw='contradiction')])
        filtered[1]['selected'] = ''
        self.assertFalse(payload(render(filtered))[0]['identical'])

    def test_invalid_comparisons_rejected(self):
        a, b = fixture()
        for rows in ([], [a], [a, a, b], [a, dict(b, context=a['context'])], [a, dict(b, target='down')],
                     [a, dict(b, model='1.5B')], [a, dict(b, selected='Blue means up.')],
                     [dict(r, method='filter', selected='Missing.') for r in (a, b)]):
            with self.assertRaises(ValueError):
                render(rows)

    def test_untrusted_answers_are_inert(self):
        marker = '</sCRiPt><img src=x onerror="alert(1)"><script>'
        page = render([dict(r, raw=marker, query=marker) for r in fixture()])
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        parser.feed(page)
        parser.close()
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn(marker, page)
        self.assertNotIn('innerHTML', page)
        self.assertIn("default-src 'none'", page)
        self.assertEqual(payload(page)[0]['reverse']['raw'], marker)
