"""Look at every case in the real browser: the ill page must say it, the healthy one and the traps must stay silent."""
import functools
import http.server
import sys
import tempfile
import threading
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parent / 'skills/thumbable/scripts'), str(HERE)]

import cases
import hints
import source
import visit
from browser import Browser

FACTS = dict(tailwind=0, libs=[], cssinjs='', next=False, breaks=[])


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_): pass


def look(names, workers=3):
    """name of the file -> (project, problems) for these pages."""
    folder = Path(tempfile.mkdtemp(prefix='thumbable-test-'))
    cases.write(folder)
    server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=server.serve_forever, daemon=True).start()
    project = source.Project(folder)
    out = {}
    with Browser() as b:
        v = visit.Look(b, project)
        first, rest = names[0], names[1:]
        results, failed, _ = v.tour(f'http://127.0.0.1:{server.server_port}/{first}.html', most=200, pages=[f'/{n}.html' for n in rest], workers=workers)
        for r in results: out[r['label'].strip('/').replace('.html', '')] = [p for p in hints.gather([r])]
    server.shutdown(); server.server_close()
    import shutil
    shutil.rmtree(folder, ignore_errors=True)
    return project, out, failed


def tell(problems): return '; '.join(f'{p["kind"]} {hints.title(p)[0]} | {hints.measured(p)} | {p["sizes"]}' for p in problems) or 'nothing'


class Pages(unittest.TestCase):
    part, parts = 0, 1

    @classmethod
    def setUpClass(cls):
        names = [f'{n}-{s}' for n in cases.CASES for s in ('ill', 'well')] + [f'trap-{n}' for n in cases.TRAPS]
        cls.names = names[cls.part::cls.parts]
        cls.project, cls.seen, cls.failed = look(cls.names)

    def test_all_were_opened(self): self.assertEqual(sorted(self.names), sorted(self.seen), self.failed)

    def test_ill(self):
        for name in [n for n in self.names if n.endswith('-ill')]:
            with self.subTest(name):
                want, got = cases.CASES[name[:-4]], [p for p in self.seen[name] if p['sure'] == cases.CASES[name[:-4]].get('sure', True)]
                mine = [p for p in got if p['kind'] == want['kind']]
                self.assertTrue(mine, f'not found. It says: {tell(got)}')
                self.assertEqual([p['kind'] for p in got if p['kind'] != want['kind'] and p['kind'] not in want.get('also', ())], [], tell(got))
                p = mine[0]; f = p['found'][0]
                if want['on']: self.assertEqual(f['name'], want['on'], tell(got))
                for k in ('why', 'how', 'sub'):
                    if k in want: self.assertEqual(f[k], want[k], tell(got))
                if 'count' in want: self.assertGreaterEqual(len({x['key'] for x in p['found']}), want['count'], tell(got))
                for s in want.get('not_on', ()): self.assertNotIn(s, p['sizes'])
                if 'not_on' in want: self.assertIn('small', p['sizes'])
                fix = hints.fix(p, self.project, FACTS)
                self.assertTrue(fix)
                if want.get('tried'): self.assertIn('Tried here', fix)
                if 'says_fix' in want: self.assertIn(want['says_fix'], fix)
                where = hints.places(p, self.project)
                self.assertTrue(where, 'no line of code')
                if 'code' in want:
                    file, line = where[0].rsplit(':', 1)
                    self.assertIn(want['code'].replace(' ', ''), self.project.lines[file][int(line) - 1].replace(' ', ''))

    def test_well(self):
        for name in [n for n in self.names if not n.endswith('-ill')]:
            with self.subTest(name): self.assertEqual([p['kind'] for p in self.seen[name] if p['sure'] or name.startswith('trap-') and name[5:] not in cases.MAYBE], [], tell(self.seen[name]))


def load_tests(loader, tests, pattern):
    """python3 -m unittest tests.test_pages runs them all; tests/all.py runs them in parts, side by side."""
    import os
    Pages.part, Pages.parts = (int(x) for x in os.environ.get('PART', '0/1').split('/'))
    return tests


if __name__ == '__main__': unittest.main()
