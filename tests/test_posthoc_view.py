"""Keep the visible evidence and the reference set separate in the offline audit."""
from html.parser import HTMLParser
import json
import unittest

from posthoc_view import render


def sample():
    arm = dict(selected=['B02.1'], cited=['B02'], raw='fern [1]', status='ok',
               em=True, citations=False, grounded=False, sentence_joint=False, abstain=None)
    pair = dict(arm, selected=['B02.1', 'A01.1'], cited=['A01', 'B02'], raw=None,
                citations=True, grounded=True, sentence_joint=True)
    return dict(id='a17', model='3B', method='graph_fusion', text='fern', answer='fern',
                query='Which mark is for a broken wheel?', context=['B02', 'A01'],
                gold=['A01', 'B02'], key=['A01.1', 'B02.1'],
                titles={'A01': 'Ticket', 'B02': 'Marks'},
                sentences={'A01.1': 'A broken wheel gets red.', 'B02.1': 'Red means fern.'},
                arms={'original': arm, 'literal': dict(arm, raw=None), 'pair': pair,
                      'reader': dict(arm, selected=[], cited=[], raw='[7]', status='invalid_id')})


def data(html):
    return json.loads(html.split('id="data" type="application/json">')[1].split('</script>')[0])


class PosthocViewTests(unittest.TestCase):
    def test_preserves_original_text_and_print_order(self):
        row = sample()
        page = render([row, dict(row, model='1.5B')])
        self.assertEqual(page, render([row, dict(row, model='1.5B')]))
        a, b = data(page)
        self.assertEqual(a['text'], 'fern')
        self.assertEqual(b['model'], '1.5B')
        self.assertEqual(list(a['sentences']), ['B02.1', 'A01.1'])
        self.assertFalse(a['arms']['original']['grounded'])
        self.assertTrue(a['arms']['pair']['grounded'])
        self.assertEqual(a['arms']['reader']['status'], 'invalid_id')
        self.assertEqual(a['arms']['reader']['selected'], [])

    def test_missing_gold_notes_stay_outside_the_context(self):
        row = sample()
        row.update(gold=['C03', 'B02'], key=['C03.1', 'B02.1'])
        row['titles']['C03'] = 'Never shown'
        item = data(render([row]))[0]
        self.assertIn('C03.1', item['key'])
        self.assertNotIn('C03', item['titles'])
        self.assertNotIn('C03.1', item['sentences'])

    def test_reject_changed_answer_unseen_quote_and_duplicate(self):
        row = sample()
        changed = dict(row, arms=dict(row['arms'], literal=dict(row['arms']['literal'], text='red')))
        unseen = dict(row, arms=dict(row['arms'], reader=dict(row['arms']['reader'], selected=['X.1'])))
        for rows in ([], [row, row], [changed], [unseen], [dict(row, context=['A01', 'A01'])]):
            with self.assertRaises(ValueError):
                render(rows)

    def test_model_text_is_inert(self):
        row = sample()
        value = '</ScRiPt><img src="x"><script>'
        row['arms']['reader']['raw'] = value
        page = render([row])
        tags = []
        parser = HTMLParser()
        parser.handle_starttag = lambda tag, attrs: tags.append(tag)
        parser.feed(page)
        self.assertEqual(tags.count('script'), 2)
        self.assertNotIn('img', tags)
        self.assertNotIn('innerHTML', page)
        self.assertIn("default-src 'none'", page)
        self.assertEqual(data(page)[0]['arms']['reader']['raw'], value)

    def test_stress_control_separates_right_and_wrong_proposals(self):
        a = dict(id='b23', variant='base', selected=['B19.1', 'B17.1'], correct=False,
                 exact=True, quotes=['Clover <img>', 'Thistle'])
        b = dict(a, selected=['B19.2', 'B17.1'], correct=True, quotes=['90 minutes', 'Thistle'])
        page = render([sample()], [a, b, dict(a, id='b17', exact=False)])
        self.assertIn('Для верных ответов · 1 / 1', page)
        self.assertIn('Для неверных ответов · 1 / 2', page)
        self.assertIn('Clover &lt;img&gt;', page)
        self.assertIn('90 minutes', page)
        self.assertEqual(data(page), data(render([sample()])))
        self.assertNotIn('id="stress"', render([sample()]))
