"""The parts that need no browser."""
import base64
import contextlib
import io
import json
import re
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'skills/thumbable/scripts'))
import browser  # noqa: E402
import hints  # noqa: E402
import source  # noqa: E402
import thumbable  # noqa: E402
import visit  # noqa: E402

PLAIN = dict(tailwind=0, libs=[], cssinjs='', next=False, breaks=[])
TW3, TW4 = dict(PLAIN, tailwind=3), dict(PLAIN, tailwind=4)


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): code = thumbable.main([str(a) for a in args])
    return code, out.getvalue()


def one(kind, **more):
    f = dict(kind=kind, tag='div', name='div.card', cls='card', says='', key='1/0', page='/', size='usual', size_='usual', state='page', sure=True, near=None, group='', home='', cause=None, tw=False)
    f.update(more)
    return dict(kind=kind, sure=f['sure'], found=[f], pages=['/'], sizes=['usual'])


class Files(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(prefix='thumb able '); self.at = Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()

    def put(self, **files):
        for name, text in files.items():
            p = self.at / '.'.join(name.replace('__', '/').rsplit('_', 1))
            p.parent.mkdir(parents=True, exist_ok=True); p.write_text(text, encoding='utf-8')
        return source.Project(self.at)

    def test_the_line_of_a_declaration(self):
        p = self.put(src__a_css='.card {\n  width: 600px;\n}\n.note {\n  width: 600px;\n}\n')
        self.assertEqual(p.declared('.note', 'width', '600px'), ('src/a.css', 5))
        self.assertEqual(p.declared('.card', 'width', '600px'), ('src/a.css', 2))
        self.assertIsNone(p.declared('.other', 'width', '7777px'))

    def test_what_is_made_by_a_tool_is_not_read(self):
        p = self.put(a_css='a{}', thumbable__before_html='<p>', node_modules__m__x_css='a{}', public__tw_css='/*! tailwindcss v4.1.0 */\n.w-1{width:4px}', js__app_js='x();' * 2000, js__mine_js='x()\n' * 2000)
        self.assertEqual(sorted(p.text), ['a.css', 'js/mine.js'])

    def test_a_source_map(self):
        p = self.put(src__a_scss='.x {\n  width: 600px;\n}\n')
        whole = dict(sources=['src/a.scss'], mappings='AAAA;EACE')
        data = lambda d: 'data:application/json;base64,' + base64.b64encode(json.dumps(d).encode()).decode()
        self.assertEqual(p.mapped(data(whole), 1, 4, None), ('src/a.scss', 2))
        self.assertEqual(p.mapped(data(dict(sections=[dict(offset=dict(line=5, column=0), map=whole)])), 6, 4, None), ('src/a.scss', 2))
        self.assertEqual(p.mapped('data:application/json;base64,e30=', 1, 4, None), (None, None))

    def test_the_names_that_a_person_wrote(self):
        self.assertEqual(source.names('_card_x7k2p_12 Shop-module__Ab3dE1__title Shop_row__Zx9Qw s-abcdefghijkl svelte-1x2y3z plain'), ['card', 'title', 'row', 'plain'])
        self.assertEqual(visit.plain('._card_x7k2p_12 .Shop-module__Ab3dE1__title.svelte-1x2y3z'), '.card .title')

    def test_the_page_of_a_site_with_plain_files(self):
        p = self.put(a__index_html='<!doctype html><head></head>', b__index_html='<!doctype html><title>x</title>\n<head></head>', b__more_html='<p>')
        p.site = 'b'
        self.assertEqual((p.named('/'), p.named('/more.html?x=1')), ('b/index.html', 'b/more.html'))
        self.assertEqual(p.head('/'), ('b/index.html', 2))

    def test_the_box_around_what_a_library_made(self):
        p = self.put(index_html='<main>\n<div id="chart"></div>\n</main>')
        self.assertEqual(p.near(dict(page='/', around=[dict(tag='div', id='', cls='zoom-tools', name='div.zoom-tools'), dict(tag='div', id='chart', cls='', name='div#chart')])), ('index.html', 2, 'div#chart'))

    def test_how_the_project_is_written(self):
        p = self.put(package_json='{"dependencies": {"tailwindcss": "^3.4.0", "@mui/material": "7"}}', a_css='@media (max-width: 700px) {}\n@media (max-width: 700px) {}\n@media (min-width: 40em) {}')
        f = p.facts()
        self.assertEqual((f['tailwind'], f['libs'], f['breaks'][0]), (3, ['MUI'], '(max-width: 700px)'))
        self.assertEqual(self.put(package_json='{"devDependencies": {"tailwindcss": "^4.0.0"}}').facts()['tailwind'], 4)

    def test_without_a_browser(self):
        self.put(index_html='<!doctype html><head><title>x</title></head><link rel=stylesheet href=a.css><p>x', a_css='.side { width: 800px; }\n@media (min-width: 900px) { .x { color: red } }\nbody { height: 100vh; }\n')
        with mock.patch.object(browser, 'find_browser', lambda: None): code, said = run('look', self.at, '--project', self.at)
        self.assertEqual(code, 3, said)
        self.assertTrue(said.startswith('NOT SEEN'))
        for s in ('a.css:1   width: 800', 'a.css:3   height: 100vh', 'no <meta name="viewport">', 'nobody has looked at the pages'): self.assertIn(s, said)
        self.assertNotIn('a.css:2', said)

    def test_an_app_that_has_to_be_started(self):
        self.put(package_json='{"scripts": {"dev": "vite"}}', index_html='<div id="root"></div><script type="module" src="/src/main.jsx"></script>')
        (self.at / 'pnpm-lock.yaml').write_text('')
        code, said = run('look', self.at, '--project', self.at)
        self.assertEqual(code, 2)
        self.assertIn('pnpm run dev', said)


class Fixes(unittest.TestCase):
    def fix(self, facts, kind, **more): return hints.fix(one(kind, **more), None, facts)

    def test_small(self):
        self.assertIn('.card { min-width: 44px; min-height: 44px }', self.fix(PLAIN, 'small', size_=[20, 20]))
        self.assertIn('pointer-coarse:min-w-11', self.fix(TW4, 'small', size_=[20, 20]))
        self.assertIn('[@media(pointer:coarse)]:min-w-11', self.fix(TW3, 'small', size_=[20, 20]))
        self.assertIn('<label>', self.fix(PLAIN, 'small', type='checkbox'))
        for facts in (PLAIN, TW3, TW4): self.assertIn('inline-flex', self.fix(facts, 'small', size_=[60, 18], flat=True))  # a height does nothing for a link in a line

    def test_zoom_changes_nothing_on_a_computer(self):
        for facts in (PLAIN, TW3, TW4): self.assertRegex(self.fix(facts, 'zoom', tag='input'), r'pointer: ?coarse|pointer-coarse')

    def test_bars(self):
        why = dict(name='div.app', selector='.app', prop='height', value='calc(100vh - 20px)', file='a.css', line=3)
        self.assertIn('height: calc(100dvh - 20px);', self.fix(PLAIN, 'bars', why=why))
        self.assertIn('h-dvh', self.fix(TW3, 'bars', cls='h-screen', why=dict(why, selector='.h-screen', value='100vh')))

    def test_a_selector_never_means_everything(self):
        f = one('small', name='a.link', cause=dict(selector='*', prop='padding', value='0'))['found'][0]
        self.assertEqual(hints.selector(f), '.link')
        f = one('small', name='a', cls='', home='footer', tag='a')['found'][0]
        self.assertEqual(hints.selector(f), 'footer a')


class Compared(unittest.TestCase):
    ROW = ['0/1', 'div', 'div.card', 'Hello', 10, 10, 200, 40, 16]

    def moved(self, **change):
        now = list(self.ROW)
        for k, v in change.items(): now[dict(x=4, w=6, h=7, font=8)[k]] = v
        visit_ = lambda row: dict(results=[dict(label='/', desk=dict(map=[row], wide=False))])
        return [d['what'] for d in thumbable.moved(visit_(self.ROW), visit_(now))]

    def test_the_computer(self):
        self.assertEqual(self.moved(), [])
        self.assertEqual(self.moved(w=202), [])
        self.assertEqual(self.moved(font=18), ['letters 16 -> 18 px'])
        self.assertEqual(self.moved(w=300), ['width 200 -> 300'])
        self.assertEqual(self.moved(x=60), ['moved sideways by 50'])


class Words(unittest.TestCase):
    def test_only_this_computer(self):
        for u in ('http://localhost:3000', 'http://127.0.0.1/x', 'http://[::1]:80', 'http://shop.localhost', 'https://app.test/a'): self.assertTrue(visit.local(u), u)
        for u in ('https://example.com', 'http://localhost.example.com', 'http://192.168.1.4', 'http://127.example.com', 'http://user@evil.com/localhost'): self.assertFalse(visit.local(u), u)
        code, said = run('look', 'https://example.com')
        self.assertEqual(code, 2)
        self.assertIn('is not on this computer', said)

    def test_commands_for_every_shell(self):
        self.assertEqual(hints.word('a b', True), '"a b"')
        self.assertEqual(hints.word('a b', False), "'a b'")
        self.assertEqual(hints.python(r'C:\Program Files\Python\python.exe', True, lambda n: None), r'& "C:\Program Files\Python\python.exe"')
        self.assertTrue(hints.python('/x/python', True, lambda n: 'py.exe' if n == 'py' else None).startswith('py -3.'))

    def test_words_of_the_app_stay_in_quotation_marks(self):
        self.assertEqual(hints.quote('Now "delete"\n all'), '"Now \'delete\' all"')
        self.assertLessEqual(len(hints.quote('x' * 500)), 50)

    def test_an_old_terminal_does_not_stop_it(self):
        out = io.TextIOWrapper(io.BytesIO(), encoding='gbk')
        with mock.patch.object(sys, 'stdout', out): hints.plain_output(); print('\u00e9 \U0001f319'); out.flush()
        self.assertIn(b'\\U0001f319', out.buffer.getvalue())

    def test_wrong_use(self):
        for args, want in ((['look', 'nowhere/at/all'], 'There is no nowhere/at/all'), (['look', 'http://localhost:1'], 'Nothing answers')):
            code, said = run(*args)
            self.assertEqual(code, 2)
            self.assertIn(want, said)

    def test_the_skill_says_what_is_there(self):
        """Every file and every option that the instructions name does exist."""
        root = HERE.parent / 'skills/thumbable'
        text = (root / 'SKILL.md').read_text(encoding='utf-8')
        for name in ('references/fixes.md', 'scripts/thumbable.py'): self.assertIn(name, text); self.assertTrue((root / name).exists())
        code = (root / 'scripts/thumbable.py').read_text(encoding='utf-8')
        for o in set(re.findall(r'(?<![\w-])--[a-z][\w-]+', text)): self.assertIn(f"'{o}'", code, o)
        head = text.split('---')[1]
        about = re.search(r'^description: (.*)$', head, re.M)[1]
        self.assertLessEqual(len(about), 1024)
        self.assertNotIn(': ', about)  # YAML would read it as something else
        self.assertIn(f'version: "{thumbable.VERSION}"', head)
        for name in ('plugin.json', 'marketplace.json'): self.assertIn(thumbable.VERSION, (HERE.parent / '.claude-plugin' / name).read_text(encoding='utf-8'))


if __name__ == '__main__': unittest.main()
