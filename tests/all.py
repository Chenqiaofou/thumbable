"""All tests, several at once: python3 tests/all.py"""
import os
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent


def main():
    began, n = time.time(), max(2, min(4, (os.cpu_count() or 2) // 2))
    jobs = [('pages', f'{i}/{n}') for i in range(n)] + [('visits.Mending', ''), ('visits.FromTheNet', ''), ('visits.Letters', ''), ('visits.Unseen', ''), ('visits.Shop', ''), ('visits.Danger', ''), ('visits.SignIn', ''), ('words', '')]
    def run(job):  # as many at once as this computer has cores
        name, part = job
        p = subprocess.run([sys.executable, '-W', 'ignore::ResourceWarning', '-m', 'unittest', f'test_{name}'], cwd=HERE, env={**os.environ, 'PART': part or '0/1', 'PYTHONIOENCODING': 'utf-8'}, stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        return name, part, p.returncode, p.stdout.decode('utf-8', 'replace')
    bad = 0
    for name, part, code, said in ThreadPoolExecutor(max(2, min(9, os.cpu_count() or 2))).map(run, jobs):
        bad += code != 0
        print(f'{"ok  " if code == 0 else "FAIL"} {name} {part}', flush=True)
        if code:
            print(said)
            if os.environ.get('GITHUB_ACTIONS'):
                for part_ in said.split('=' * 70)[1:7]: print('::error::' + part_.strip()[:900].replace('%', '%25').replace('\n', '%0A'))
    print(f'{len(jobs) - bad} of {len(jobs)} groups passed in {time.time() - began:.0f} s, with Python {sys.version.split()[0]}')
    return 1 if bad else 0


if __name__ == '__main__': sys.exit(main())
