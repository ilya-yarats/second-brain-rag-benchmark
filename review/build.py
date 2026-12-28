"""Build the self-contained HTML from the verified benchmark and strict TypeScript."""
import argparse
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))

from audit import build_payload


def render():
    compiler = HERE / 'node_modules/typescript/bin/tsc'
    if not compiler.exists():
        raise SystemExit('Install the pinned compiler with npm ci --prefix review')
    with tempfile.TemporaryDirectory() as tmp:
        dest = Path(tmp) / 'review.js'
        subprocess.run(['node', str(compiler), '--strict', '--target', 'es2021',
                        '--module', 'none', '--noEmitOnError', '--outFile', str(dest),
                        str(HERE / 'review.ts')], check=True)
        script = dest.read_text(encoding='utf8')
    payload = json.dumps(build_payload(), sort_keys=True, separators=(',', ':'), allow_nan=False)
    # JSON is inside a script element. Encode '<' even for a literal closing tag.
    template = (HERE / 'index.html').read_text(encoding='utf8')
    return (template.replace('/*STYLE*/', (HERE / 'style.css').read_text(encoding='utf8'))
            .replace('/*SCRIPT*/', script).replace('/*DATA*/', payload.replace('<', r'\u003c')))


if __name__ == '__main__':
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument('--check', action='store_true')
    args = cli.parse_args()
    output = HERE.parent / 'results/review.html'
    html = render()
    if args.check:
        if not output.is_file() or html != output.read_text(encoding='utf8'):
            raise SystemExit('Stale viewer. Run npm run build --prefix review.')
        print('Viewer matches the checked logs and source.')
    else:
        output.write_text(html, encoding='utf8')
        print('Built results/review.html')
