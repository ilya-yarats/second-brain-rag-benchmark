"""Regression tests for the offline contradiction review."""
from html.parser import HTMLParser
import json
import unittest

from verify_view import render


def sample():
    return dict(scope='test', id='h01', variant='conflict', order='original',
                query='How many seats?', text='9', link='Use the new hall.',
                facts=['The new hall holds 9.', 'The new hall holds 12.'],
                overlap=[['new', 'hall'], ['new', 'hall']], expected='conflict',
                decisions={'span': 'support', 'lexical': 'conflict', '1.5B': 'invalid', '3B': 'wrong'},
                raw={'1.5B': 'unclear', '3B': 'W'})


def rows(page):
    return json.loads(page.split('id="data" type="application/json">')[1].split('</script>')[0])


class VerificationView(unittest.TestCase):
    def test_reversal_preserves_supplied_order_and_invalid_reply(self):
        a = sample()
        b = dict(a, order='reverse', facts=a['facts'][::-1], hidden_label='exclude')
        page = render([a, b])
        self.assertEqual(page, render([a, b]))
        original, reverse = rows(page)
        self.assertEqual(original, a)
        self.assertEqual(reverse['facts'], a['facts'][::-1])
        self.assertNotIn('hidden_label', reverse)
        self.assertEqual(reverse['decisions']['1.5B'], 'invalid')
        self.assertEqual(reverse['raw']['1.5B'], 'unclear')

    def test_replay_allows_opposite_proposals_with_the_same_source_pair(self):
        a = dict(sample(), scope='replay', id='b23', variant='base', expected='wrong')
        b = dict(a, expected='support', text='12')
        self.assertEqual(rows(render([a, b])), [a, b])

    def test_reject_unrecognized_inputs(self):
        a = sample()
        bad = dict(a['decisions'], lexical='reject')
        for records in ([], [a, a], [dict(a, scope='unknown')], [dict(a, facts=['one'])],
                        [dict(a, decisions=bad)], [dict(a, overlap=[[]])], [dict(a, expected='none')]):
            with self.assertRaises(ValueError):
                render(records)

    def test_output_is_inert(self):
        a = sample()
        text = '</ScRiPt><img src="x"><script>'
        a['raw']['3B'] = text
        a['facts'][1] = text
        page = render([a])
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        parser.feed(page)
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn('innerHTML', page)
        self.assertIn("default-src 'none'", page)
        self.assertEqual(rows(page)[0], a)
