"""Checks for embedding and comparing saved runs without executing their output."""
import json
import unittest
from html.parser import HTMLParser

from citation_view import render


def sample():
    row = dict(id='b23', kind='bridge', query='Which destination?', answer='Elm',
               gold=['A', 'B'], context=['A', 'B'], method='graph_fusion', model='1.5B',
               condition='direct', text='Elm', raw='Elm [1]', cited=['A'], status='ok',
               em=True, citation_complete=False, citations=False, grounded=False, abstain=None)
    second = dict(row, model='3B', condition='json_steps', cited=['A', 'B'],
                  raw='{"answer":"Elm","steps":[{"source":1,"claim":"Text"},{"source":2,"claim":"Elm"}]}',
                  steps=[dict(note='A', claim='Text', in_note=True, in_key=True),
                         dict(note='B', claim='Elm', in_note=False, in_key=False)],
                  citation_complete=True, citations=True, grounded=True)
    unknown = dict(row, id='c06', kind='unanswerable', query='How far?', gold=[], cited=[],
                   raw='UNKNOWN', text='UNKNOWN', answer='UNKNOWN', abstain=True,
                   em=None, citation_complete=None, citations=None, grounded=None)
    notes = {k: dict(title=k, body='Text', links=[]) for k in ('A', 'B')}
    return dict(notes=notes, rows=[row, second, unknown, dict(row, method='bm25')])


class CitationViewTests(unittest.TestCase):
    def test_sparse_runs_round_trip(self):
        payload = sample()
        html = render(payload)
        self.assertEqual(html, render(payload))
        data = html.split('<script type="application/json" id="data">')[1].split('</script>')[0]
        self.assertEqual(json.loads(data), payload)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn('src=', html)

    def test_outputs_cannot_end_script(self):
        payload = sample()
        attack = '</ScRiPt><img src=x onerror="alert(1)"><script>'
        payload['rows'][0]['raw'] = attack
        payload['rows'][1]['steps'][0]['claim'] = attack
        payload['notes']['A']['body'] = attack
        parser = HTMLParser()
        tags = []
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        html = render(payload)
        parser.feed(html)
        parser.close()
        self.assertNotIn('img', tags)
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn(attack, html)
        self.assertNotIn('innerHTML', html)

    def test_reparsing_preserves_original_trace_and_step_checks(self):
        payload = sample()
        numeric = dict(payload['rows'][0], model='1.5B saved', answer='90 minutes',
                       text='90 minutes', raw='90 minutes [1]', number_found=False)
        steps = payload['rows'][1]
        fenced = '```json\n[' + steps['raw'] + ']\n```'
        strict = dict(steps, raw=fenced, status='format', steps=[], text='', cited=[],
                      em=False, citation_complete=False, citations=False, grounded=False)
        relaxed = dict(steps, raw=fenced, condition='unwrap_steps')
        payload['rows'] = [numeric, strict, relaxed]
        html = render(payload)
        rows = json.loads(html.split('<script type="application/json" id="data">')[1].split('</script>')[0])['rows']
        self.assertIs(rows[0]['number_found'], False)
        self.assertEqual(rows[1]['raw'], rows[2]['raw'])
        self.assertEqual(rows[1]['steps'], [])
        self.assertEqual(rows[2]['steps'], steps['steps'])

    def test_diagnostic_excluded(self):
        payload = sample()
        payload['rows'][1]['scope'] = 'diagnostic'
        with self.assertRaisesRegex(ValueError, 'full contexts'):
            render(payload)

    def test_duplicate_or_empty_rows_rejected(self):
        payload = sample()
        row = payload['rows'][0]
        for rows in ([], [row, dict(row, text='Changed')]):
            with self.assertRaises(ValueError):
                render(dict(payload, rows=rows))
