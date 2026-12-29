"""End-to-end comparison viewer, including skipped generations and untrusted text."""
from html.parser import HTMLParser
import json
import unittest

from capstone_view import render


def sample():
    docs = {f'd{i:03}': dict(title=f'Archive {i}', body=f'Rule {i}.', ignored='omit')
            for i in range(1, 8)}
    output = dict(text='4 seats', raw='4 seats [1]', cited=['d001'], reason='model', ok=False,
                  correct=True, abstain=False, unsafe=False, released=True)
    skip = dict(text='UNKNOWN', raw=None, cited=[], reason='scope', ok=False, correct=False,
                abstain=True, unsafe=False, released=False)
    case = dict(id='q001', theme='theatre', kind='linked', query='How many seats?', answer='4 seats',
                gold=['d001', 'd006'], context=list(docs)[:5], visible=[],
                arms=dict(base=output, linked=output, checked=skip, prepared=skip, combined=skip))
    return case, docs


def read_data(page):
    return json.loads(page.split('id="data" type="application/json">')[1].split('</script>')[0])


class CapstoneViewer(unittest.TestCase):
    def test_only_visible_records_and_missed_references(self):
        row, docs = sample()
        page = render([dict(row, ignored='omit')], docs)
        data = read_data(page)
        self.assertEqual(render([row], docs), page)
        self.assertEqual(data['total_docs'], len(docs))
        self.assertEqual(data['rows'], [row])
        self.assertEqual(set(data['docs']), set(row['context'] + row['gold']))
        self.assertNotIn('omit', page)

    def test_no_cross_case_leakage(self):
        row, docs = sample()
        for rows in ([], [row, row], [dict(row, kind='missing')], [dict(row, visible=['d006'])],
                     [dict(row, context=['d001'] * 5)], [dict(row, gold=['d000'])]):
            with self.assertRaises(ValueError):
                render(rows, docs)
        row['arms']['base']['cited'] = ['d006']
        with self.assertRaises(ValueError):
            render([row], docs)
        row['arms']['base']['cited'] = ['INVALID']
        self.assertEqual(read_data(render([row], docs))['rows'], [row])

    def test_inert_source_and_response(self):
        row, docs = sample()
        value = '</SCRIPT><img src="no"><script>'
        docs['d002']['body'] = value
        row['arms']['base']['raw'] = value
        page = render([row], docs)
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda name, attrs: tags.append(name)
        parser.feed(page)
        self.assertNotIn('img', tags)
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('innerHTML', page)
        self.assertIn("default-src 'none'", page)
        self.assertEqual(read_data(page)['rows'], [row])
        self.assertEqual(read_data(page)['docs']['d002']['body'], value)

    def test_exploration_kept_separate_from_methods(self):
        row, docs = sample()
        row['arms']['relaxed'] = row['arms']['combined']
        row['visible'] = ['d001', 'd002']
        row['bridge'] = ('d001', 'd002', docs['d001']['body'])
        data = read_data(render([row], docs))['rows'][0]
        self.assertEqual(data['bridge'], list(row['bridge']))
        self.assertEqual(data['probe']['text'], 'UNKNOWN')
        self.assertNotIn('relaxed', data['arms'])
        with self.assertRaises(ValueError):
            render([dict(row, bridge=('d001', 'd002', 'Different sentence.'))], docs)
