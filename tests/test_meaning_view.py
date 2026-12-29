"""Regression checks for the paired wording viewer."""
from html.parser import HTMLParser
import json
import unittest

from meaning_view import render


def sample():
    return dict(id='s01', variant='conflict', wording='rewrite', order='original',
                query='How many seats?', text='9 seats', link='Use the central hall.',
                facts=['The central hall holds 9 seats.', 'There are 12 seats in the main hall.'],
                expected='conflict',
                decisions=dict(lexical='support', direct1='invalid', parts1='wrong',
                               direct3='missing', parts3='conflict'),
                raw={'1.5B': dict(direct='unclear', parts=['N', 'Y']),
                     '3B': dict(direct='M', parts=['Y', 'Y'])})


def extract(page):
    return json.loads(page.split('id="data" type="application/json">')[1].split('</script>')[0])


class MeaningViewer(unittest.TestCase):
    def test_display_order_and_replies_are_not_normalized(self):
        a = sample()
        b = dict(a, order='reverse', facts=a['facts'][::-1], hidden='omit',
                 raw={'1.5B': dict(direct='S', parts=['Y', 'N']), '3B': a['raw']['3B']})
        page = render([a, b])
        self.assertEqual(page, render([a, b]))
        x, y = extract(page)
        self.assertEqual(x, a)
        self.assertEqual(y['facts'], a['facts'][::-1])
        self.assertEqual(y['raw'], b['raw'])
        self.assertNotIn('hidden', y)

    def test_wordings_and_scenarios_are_separate(self):
        a = sample()
        b = dict(a, wording='alias')
        c = dict(a, variant='support', expected='support')
        d = dict(a, variant='agree', expected='support')
        self.assertEqual(extract(render([a, b, c, d])), [a, b, c, d])

    def test_reject_broken_records(self):
        a = sample()
        raw = dict(a['raw'])
        raw['1.5B'] = dict(direct='W', parts=['Y'])
        for rows in ([], [a, a], [dict(a, variant='agree')], [dict(a, order='x')],
                     [dict(a, facts=['only one'])], [dict(a, wording='new')], [dict(a, raw=raw)],
                     [dict(a, decisions=dict(a['decisions'], lexical='hmm'))]):
            with self.assertRaises(ValueError):
                render(rows)

    def test_output_is_inert(self):
        a = sample()
        value = '</ScRiPt><img src="x"><script>'
        a['raw']['3B']['parts'][0] = value
        a['facts'][1] = value
        page = render([a])
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        parser.feed(page)
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn('innerHTML', page)
        self.assertIn("default-src 'none'", page)
        self.assertEqual(extract(page), [a])

    def test_optional_diagnostic_keeps_original_verdict(self):
        a = sample()
        d = dict(threshold=-2.0, values=[-1.0, -4.0], choices=['Y', 'N'], decision='support')
        page = render([dict(a, diagnostic=dict(d, ignored='omit'))])
        self.assertEqual(extract(page), [dict(a, diagnostic=d)])
        self.assertIn('id="adjustedTotals"', page)
