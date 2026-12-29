"""The offline evidence viewer embeds the original records without running any of them."""
import json
import unittest
from html.parser import HTMLParser

from bridge_view import render


def sample():
    note = dict(rank=3, title='Archive', body='The green label maps to the copper box.', id='n')
    return dict(id='item', model='1.5B', method='graph_fusion', scope='focus', style='direct',
                arm='base', query='Which box?', context=[note], target='UNKNOWN', gold=[],
                raw='copper [2]', text='copper', refs=[2], valid=True, match=False,
                joint=False, roles_ok=None, key='')


class BridgeViewTests(unittest.TestCase):
    def test_comparisons_are_distinct_and_round_trip(self):
        row = sample()
        rows = [row, dict(row, arm='no_first', raw='UNKNOWN'), dict(row, model='3B'),
                dict(row, method='bm25'), dict(row, style='roles'), dict(row, scope='control')]
        html = render(rows)
        self.assertEqual(html, render(rows))
        self.assertEqual(json.loads(html.split('id="data">')[1].split('</script>')[0]), rows)
        self.assertIn('lang="ru"', html)

    def test_sources_and_answers_are_inert(self):
        marker = '</sCriPT><img src=x onerror="alert(1)"><script>'
        row = sample()
        row['raw'] = row['context'][0]['title'] = marker
        html = render([row])
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        parser.feed(html)
        parser.close()
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn(marker, html)
        self.assertIn("default-src 'none'", html)
        self.assertNotIn('innerHTML', html)
        self.assertEqual(json.loads(html.split('id="data">')[1].split('</script>')[0]), [row])

    def test_empty_duplicate_or_missing_baseline(self):
        row = sample()
        for rows in ([], [row, row], [dict(row, arm='link')], [row, dict(row, arm='link', model='3B')]):
            with self.assertRaises(ValueError):
                render(rows)
