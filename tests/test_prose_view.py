"""The offline viewer keeps the two tasks and their reference labels distinct."""
import json
import unittest
from html.parser import HTMLParser

from prose_view import render


def data(html):
    return json.loads(html.split('id="data" type="application/json">')[1].split('</script>')[0])


def sample():
    gold = ['2024-05-01', '2024-06-30']
    note = dict(id='h01', split='test', rank=1, arm='plain', method='first',
                body='From May 1 through June 30, 2024, use the south gate.',
                gold=gold, pred=gold, raw=None, correct=True, question='Which gate should I use?')
    other = dict(note, rank=2, body='Use the ramp in July 2024.', gold=['2024-07-01', '2024-07-31'],
                 pred=None, correct=False)
    decision = dict(id='h01', probe='edge', order='orig', method='first', stamp='2024-07-01',
                    ranks=[1, 2], gold=2, pred=None, correct=False, raw=None)
    return note, other, decision


class ProseViewTests(unittest.TestCase):
    def test_distractor_is_separate_from_the_plain_text(self):
        a, b, d = sample()
        noise = dict(a, arm='noise', body='Scanned on 1 May 2025. '+a['body'], pred=None, correct=False)
        rows = [a, noise, b]
        page = render(rows, [d])
        self.assertEqual(page, render(rows, [d]))
        note = data(page)[0]['notes']['1']
        self.assertEqual(note['gold'], a['gold'])
        self.assertEqual(note['arms']['plain']['body'], a['body'])
        self.assertEqual(note['arms']['noise']['body'], noise['body'])
        self.assertTrue(note['arms']['plain']['methods']['first']['correct'])
        self.assertFalse(note['arms']['noise']['methods']['first']['correct'])

    def test_order_and_source_ids_are_preserved(self):
        a, b, d = sample()
        rev = dict(d, order='reverse', ranks=[2, 1])
        direct = dict(rev, method='direct3', raw='[2]', pred=2, correct=True)
        result = data(render([a, b], [d, rev, direct]))[0]['probes']['edge']
        self.assertEqual(result['orig']['ranks'], [1, 2])
        self.assertEqual(result['reverse']['ranks'], [2, 1])
        self.assertEqual(result['reverse']['gold'], 2)
        self.assertEqual(result['reverse']['methods']['direct3']['pred'], 2)
        self.assertNotIn('direct3', result['orig']['methods'])

    def test_malformed_output_is_not_a_clean_refusal(self):
        a, _, d = sample()
        a = dict(a, method='3B', gold=None, pred=None, raw='?', correct=False)
        refusal = dict(a, method='1.5B', raw='UNKNOWN', correct=True)
        d = dict(d, probe='unknown', ranks=[1], method='direct3', gold=None, pred=-1, raw='?')
        group = data(render([a, refusal], [d]))[0]
        out = group['notes']['1']['arms']['plain']['methods']
        self.assertFalse(out['3B']['correct'])
        self.assertTrue(out['1.5B']['correct'])
        self.assertEqual(group['probes']['unknown']['orig']['methods']['direct3']['pred'], -1)

    def test_reject_inconsistent_identifiers_or_labels(self):
        a, b, d = sample()
        for rows, choices in [
                ([], []), ([a, a], []), ([dict(a, arm='noise')], []),
                ([a, dict(a, method='3B', body='Changed')], []),
                ([a, dict(a, arm='noise', gold=None)], []),
                ([a, dict(b, question='Changed')], []),
                ([a, b], [d, d]), ([a, b], [dict(d, ranks=[2, 2])]),
                ([a, b], [dict(d, gold=8)]), ([a, b], [d, dict(d, method='oracle', stamp='2024-07-02')])]:
            with self.assertRaises(ValueError):
                render(rows, choices)

    def test_script_tags_in_prose_are_inert(self):
        a, _, _ = sample()
        value = '</sCrIpT><img src=x><script>'
        html = render([dict(a, raw=value, question=value, body=value)], [])
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        parser.feed(html)
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn('innerHTML', html)
        self.assertIn("default-src 'none'", html)
        self.assertEqual(data(html)[0]['question'], value)
