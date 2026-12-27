"""Trace one frozen prediction back to the exact notes sent to the reader."""
import argparse
import json
from dataio import ROOT, load
from benchmark import generation

if __name__ == "__main__":
    docs, questions = load()
    cases = {q["id"]: q for q in questions}
    ap = argparse.ArgumentParser()
    ap.add_argument('case', choices=list(cases))
    ap.add_argument('--method', choices=['bm25', 'graph_fusion'], default='graph_fusion')
    args = ap.parse_args()
    case = cases[args.case]
    records = json.loads((ROOT / 'results/answers.json').read_text())['results']
    item = next(r for r in records if r['method'] == args.method and r['case'] == args.case)
    print(case['query'], '\n')
    print('Expected', case['answer'], case['gold'])
    print('Received', item['output'])
    print('Scores  ', generation(item['output'], item['context'], case))
    for number, key in enumerate(item['context'], 1):
        print(f"\n[{number}] {key}  {docs[key]['title']}")
        print(docs[key]['body'])
    for key in sorted(set(case['gold']) - set(item['context'])):
        print(f"\nMissing {key}  {docs[key]['title']}")
        print(docs[key]['body'])
