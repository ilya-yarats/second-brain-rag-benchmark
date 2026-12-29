"""No model or external assets are needed to package the follow-up comparison."""
import json
import unittest
from html.parser import HTMLParser

from pointer_view import render


def sample():
    notes = {'A': dict(title='Paper archive', body='An amber mark indicates a tear.'),
             'B': dict(title='Repair log', body='The amber queue goes to Elm.')}
    response = dict(raw='Elm [1]', text='Elm', cited=['A'], em=True, citations=False,
                    grounded=False, abstain=None, status='ok', quoted_pass=None,
                    selected=[], lookup=[], exact_sentences=None)
    before = dict(response, selected=['A.1'], lookup=['A.1', 'B.1'], exact_sentences=False)
    after = dict(before, selected=['B.1'], lookup=['B.1', 'A.1'], cited=['B'])
    case = dict(id='b23', method='graph_fusion', model='3B', kind='bridge',
                query='Which workshop handles a tear?', answer='Elm', gold=['A', 'B'],
                context=['A', 'B'], key=['A.1', 'B.1'],
                sentences={k+'.1': n['body'] for k,n in notes.items()},
                arms=dict(direct=response, swap=response, sentences=before, relabel=after),
                previous=dict(selection=dict(before, status='selected', lookup=[]),
                              json_set=response, json_steps=dict(response, quoted_pass=False)))
    return dict(notes=notes, rows=[case])


def embedded(html):
    return json.loads(html.split('<script type="application/json" id="data">')[1].split('</script>')[0])


class PointerViewTests(unittest.TestCase):
    def test_same_question_in_multiple_runs_preserves_number_maps(self):
        payload = sample()
        row = payload['rows'][0]
        payload['rows'].extend([dict(row, model='1.5B'), dict(row, method='bm25')])
        html = render(payload)
        self.assertEqual(html, render(payload))
        self.assertEqual(embedded(html), payload)
        self.assertIn('lang="ru"', html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn('src=', html)

    def test_missing_reference_and_invalid_rank_preserved(self):
        payload = sample()
        row = payload['rows'][0]
        row['key'].append('C.1')
        row['arms']['relabel'].update(status='invalid_id', raw='Elm [0]', selected=[], cited=['INVALID'])
        self.assertEqual(embedded(render(payload)), payload)

    def test_quotes_and_model_text_are_inert(self):
        payload = sample()
        attack = '</ScRiPt><img src=x onerror="alert(1)"><script>'
        row = payload['rows'][0]
        row['sentences']['A.1'] = attack
        row['previous']['json_steps']['raw'] = attack
        parser = HTMLParser()
        tags = []
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        html = render(payload)
        parser.feed(html)
        parser.close()
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn(attack, html)
        self.assertNotIn('innerHTML', html)
        self.assertEqual(embedded(html), payload)

    def test_duplicate_or_empty_rows_rejected(self):
        payload = sample()
        for rows in ([], payload['rows'] * 2):
            with self.assertRaises(ValueError):
                render(dict(payload, rows=rows))
