"""Check the study index, architecture scores and the article's citation audit."""
import json
import re
import unittest
from xml.etree import ElementTree

from dataio import ROOT
import verify_release


class Release(unittest.TestCase):
    def test_readme_links_to_search_and_archived_study(self):
        readme = (ROOT / 'README.md').read_text()
        links = re.findall(r'\]\((.*?)\)', readme)
        self.assertIn('https://second-brain-rag-lab.vercel.app/', links)
        for path in ('evidence/README.md', 'ARCHIVE.md'):
            self.assertIn(path, links)
            self.assertTrue((ROOT / path).is_file(), path)

    def test_study_guide(self):
        archive = (ROOT / 'ARCHIVE.md').read_text()
        rows = [line for line in archive.splitlines() if re.match(r'^\| \d+ \|', line)]
        self.assertEqual(len(rows), 13)
        self.assertEqual(len(verify_release.CHECKS), len(rows))
        for i, (row, scripts) in enumerate(zip(rows, verify_release.CHECKS, strict=True), 1):
            links = re.findall(r'\]\((.*?)\)', row)
            self.assertEqual(links[0], f'EXPERIMENT-{i}.md')
            self.assertTrue(links[1].endswith('/REPORT.md'))
            self.assertEqual(links[2], links[1].replace('REPORT.md', 'review.html'))
            for path in [*links, *[script+'.py' for script in scripts]]:
                self.assertTrue((ROOT / path).is_file(), path)

    def test_architecture_and_archived_scores(self):
        systems = json.loads((ROOT / 'results/capstone/metrics.json').read_text())['systems']
        diagram = ElementTree.parse(ROOT / 'docs/architecture.svg')
        archive = (ROOT / 'ARCHIVE.md').read_text()
        for name in ('base', 'linked', 'checked', 'prepared', 'combined'):
            with self.subTest(name=name):
                row = systems[name]
                label = diagram.find(f'.//*[@id="{name}"]')
                self.assertEqual(''.join(label.itertext()), f"{row['joint']} / 140")
                line = next(line for line in archive.splitlines() if line.startswith('| '+name.title()+' ·'))
                self.assertEqual([int(n) for n in re.findall(r'\d+', line)],
                                 [row[k] for k in ('correct', 'joint', 'two', 'refusals', 'released')])

    def test_cited_replies_on_cases_requiring_refusal(self):
        rows = json.loads((ROOT / 'results/capstone/observations.json').read_text())
        subset = [r for r in rows if r['answer'] is None]
        self.assertEqual(len(subset), 60)
        answered = [r for r in subset if r['arms']['base']['released']]
        self.assertEqual(len(answered), 57)
        for r in subset:
            self.assertEqual(r['arms']['base']['text'], r['arms']['linked']['text'])
        for name, count in [('base', 34), ('linked', 57)]:
            self.assertEqual(sum(bool(set(r['arms'][name]['cited']) & set(r['context']))
                                 for r in answered), count)
        example = next(r['arms'] for r in answered if r['id'] == 'q013')
        self.assertEqual(example['base']['text'], '13')
        self.assertEqual(example['base']['cited'], [])
        self.assertEqual(example['linked']['cited'], ['d005', 'd144'])
