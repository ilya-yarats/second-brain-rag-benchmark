"""Post-hoc parser sensitivity. Reuse the exact selector output, never its prose."""
import argparse
import json
import re
from pathlib import Path

import dataio
import passage_run as job
from report import require


def recover(raw, entries):
    """Read bracketed capital letters with extra prose, or a single bare capital letter."""
    labels = re.findall(r'\[([A-Z])\]', raw)
    if not labels and re.fullmatch('[A-Z]', raw.strip()):
        labels = [raw.strip()]
    return job.decode(' '.join('[' + x + ']' for x in labels), entries)[0]


def rerun(folder, models_path):
    docs, qs, saved = job.frozen()
    before = json.loads((folder / 'run.json').read_text())
    out = folder / 'sensitivity.json'
    if out.exists():
        raise ValueError(f'{out} exists. Use a fresh folder.')
    log = {'source': job.digest(folder/'run.json'), 'program':job.digest(Path(__file__)),
           'rows':[]}
    run = job.local_reader(models_path)
    for row, ref in zip(before['rows'], saved, strict=True):
        point = {k:ref[k] for k in ('case','method','context')}
        require(all(row[k] == v for k, v in point.items()), 'Changed context')
        if row['status'] != 'format':
            continue
        entries = job.candidates(docs, row['context'])
        ids = recover(row['extraction']['raw'], entries)
        if not ids:
            continue
        prompt = job.answer_prompt(docs,row['context'],entries,ids,qs[row['case']]['query'])
        log['rows'].append(dict(point, selected=ids, response=run(prompt)))
    dataio.dump(out,log)
    print('Replayed final reader for', len(log['rows']), 'modified rows')


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('--models', type=Path, required=True)
    parser.add_argument('--folder', type=Path, default=job.FOLDER)
    args = parser.parse_args()
    rerun(args.folder,args.models)
