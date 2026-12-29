"""Check all 13 experiments offline, without changing the archived results."""
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
CHECKS = (
    ('audit',),
    ('passage_score', 'passage_view'),
    ('citation_score',),
    ('pointer_score',),
    ('example_score',),
    ('bridge_score',),
    ('order_score',),
    ('temporal_score',),
    ('prose_score',),
    ('posthoc_score',),
    ('verify_score',),
    ('meaning_score',),
    ('capstone_score',),
)


def main():
    if sys.version_info < (3, 11):
        raise SystemExit('Use Python 3.11 or later.')
    python = [sys.executable, '-B', '-X', 'utf8']
    for number, scripts in enumerate(CHECKS, 1):
        for name in scripts:
            print(f'[{number:02d}/{len(CHECKS)}] {name}', flush=True)
            subprocess.run([*python, name + '.py', '--check'], cwd=ROOT, check=True)
    subprocess.run([*python, '-m', 'unittest', '-q'], cwd=ROOT, check=True)
    print('All 13 offline replays and the test suite passed.')


if __name__ == '__main__':
    main()
