"""Whole visits, from the command to what it says: mending, a change that hurts the computer, danger, a sign-in."""
import contextlib
import http.server
import io
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'skills/thumbable/scripts'))
import browser  # noqa: E402
import thumbable  # noqa: E402
import visit  # noqa: E402

HEAD = '<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Beanline</title><link rel="stylesheet" href="app.css"></head><body>'
BASE = 'body{margin:0;font:16px/1.5 system-ui}main{padding:16px}button{min-height:44px;min-width:44px;font-size:16px}\n'


def run(*args):
    out = io.StringIO()
    with contextlib.redirect_stdout(out): code = thumbable.main([str(a) for a in args])
    return code, out.getvalue()


@contextlib.contextmanager
def app(pages):
    """A small app that writes down everything that is asked of it."""
    asked = []

    class App(http.server.BaseHTTPRequestHandler):
        def log_message(self, *_): pass
        def answer(self):
            asked.append(f'{self.command} {self.path}')
            body = BASE.encode() if self.path == '/app.css' else pages.get(self.path, '').encode()
            self.send_response(200 if body else 404)
            self.send_header('Content-Type', 'text/css' if self.path.endswith('.css') else 'text/html; charset=utf-8'); self.send_header('Content-Length', str(len(body))); self.end_headers(); self.wfile.write(body)
        do_GET = do_POST = do_DELETE = do_PUT = answer
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), App)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    try: yield f'http://127.0.0.1:{s.server_port}/', asked
    finally: s.shutdown(); s.server_close()


class Folder(unittest.TestCase):
    def setUp(self): self.tmp = tempfile.TemporaryDirectory(prefix='thumb able '); self.at = Path(self.tmp.name)
    def tearDown(self): self.tmp.cleanup()
    def put(self, name, text): (self.at / name).write_text(text, encoding='utf-8')
    def look(self, *more): return run('look', self.at, '--project', self.at, *more)


class Mending(Folder):
    PAGE = HEAD + '<main><h1>Orders</h1><div class="bar"><b>Twelve orders are open</b></div><input aria-label="Search" class="find"></main></body></html>'
    ILL = BASE + '.bar{width:600px;background:#eee}\n.find{font-size:13px}\n'

    def test_mended(self):
        self.put('index.html', self.PAGE); self.put('app.css', self.ILL)
        code, said = self.look()
        self.assertEqual(code, 1, said)
        self.assertIn('2 things to fix', said)
        self.assertIn('app.css:2', said)
        self.assertIn('app.css:3', said)
        self.assertIn('Suggested next step', said)
        self.assertTrue((self.at / 'thumbable/phones.png').exists())
        self.put('app.css', BASE + '.bar{max-width:600px;background:#eee}\n.find{font-size:13px}\n@media (pointer:coarse){.find{font-size:16px}}\n')
        code, said = self.look()
        self.assertEqual(code, 0, said)
        self.assertIn('2 fixed, 0 left, 0 new', said)
        self.assertIn('On a computer it looks the same as before', said)
        page = (self.at / 'thumbable/before-after.html').read_text(encoding='utf-8')
        self.assertNotIn(str(self.at), page)
        self.assertNotIn('src="http', page)
        self.assertEqual(sorted(p.name for p in self.at.iterdir()), ['app.css', 'index.html', 'thumbable'])
        self.assertEqual((self.at / 'thumbable/.gitignore').read_text(), '*\n')

    def test_pages_behind_a_hash(self):
        """Only the part after the # changes: every one is a page, each is opened afresh, and it does not wait for ever."""
        self.put('app.css', BASE + '.bar{width:600px}')
        self.put('index.html', HEAD + """<main id="m"></main><script>
const show=()=>{m.innerHTML='<h1>'+(location.hash||'#/')+'</h1><a href="#/">All</a> <a href="#/done">Done</a>'+(location.hash=='#/done'?'<div class="bar">Twelve orders are done</div>':'')};addEventListener('hashchange',show);show()</script></body></html>""")
        began = time.time()
        code, said = self.look()
        self.assertIn('Opened 2 pages', said)
        self.assertIn('on /#/done', said)
        self.assertLess(time.time() - began, 60)

    def test_a_page_that_came_later(self):
        """The second visit looks at the same pages, and names a page that nobody has seen."""
        self.put('index.html', HEAD + '<main><h1>Orders</h1></main></body></html>'); self.put('people.html', HEAD + '<main><h1>People</h1></main></body></html>'); self.put('app.css', BASE)
        code, said = self.look()
        self.assertEqual(code, 0, said)
        self.assertNotIn('Not looked at yet', said)
        self.put('index.html', HEAD + '<main><h1>Orders</h1><p><a href="people.html" style="display:block;padding:12px 0">All the people</a></p></main></body></html>')
        code, said = self.look()
        self.assertIn('Not looked at yet: /people.html. To look at them as well: --most 10. Only at some: --pages /people.html', said)

    def test_more_pages_on_a_later_visit(self):
        """What the advice says has to work: the button that was left out is looked at, also in the visits after that."""
        self.put('index.html', HEAD + '<nav><button onclick="v.innerHTML=\'<div class=bar>Twelve orders are open</div>\'">Orders</button></nav><main id="v"><h1>Home</h1></main></body></html>'); self.put('app.css', BASE + '.bar{width:600px}')
        for n, more in enumerate((['--most', 1], [], ['--most', 10], [])):
            code, said = self.look(*more)
            if n < 2:
                self.assertEqual(code, 0, said)
                self.assertIn('Not looked at yet: / > Orders. To look at them as well: --most 10\n', said)
            else:
                self.assertNotIn('Not looked at yet', said)
                self.assertIn('0 fixed, 1 left, 0 new', said)  # nobody had seen it, so the repair did not break it
        self.put('app.css', BASE + '.bar{max-width:600px}')
        code, said = self.look()
        self.assertIn('1 fixed, 0 left, 0 new', said)
        self.assertIn('/ > Orders', (self.at / 'thumbable/before-after.html').read_text(encoding='utf-8'))

    @unittest.skipUnless(shutil.which('lsof'), 'only lsof knows in which folder a server runs')
    def test_another_app(self):
        """Another project has the port. It is not measured, and does not become the "before" of this one."""
        with tempfile.TemporaryDirectory() as other:
            for folder in (other, self.at): (Path(folder) / 'package.json').write_text('{"scripts":{"dev":"vite"}}')
            (Path(other) / 'index.html').write_text(self.PAGE)
            server = subprocess.Popen([sys.executable, '-c', 'import http.server as h;s=h.HTTPServer(("127.0.0.1",0),h.SimpleHTTPRequestHandler);print(s.server_port,flush=True);s.serve_forever()'], cwd=other, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True)
            try:
                url = f'http://127.0.0.1:{server.stdout.readline().strip()}/'
                code, said = run('look', url, '--project', self.at)
                self.assertEqual(code, 2, said)
                self.assertIn('is another app', said)
                self.assertIn('npm run dev', said)
                self.assertFalse((self.at / 'thumbable/data/before.json').exists())
                code, said = run('look', url, '--project', other)
                self.assertEqual(code, 1, said)
            finally: server.kill(); server.wait(); server.stdout.close()

    def test_the_computer_was_hurt(self):
        self.put('index.html', self.PAGE); self.put('app.css', self.ILL)
        self.look('--quiet')
        self.put('app.css', BASE + '.bar{width:100%;background:#eee}\n.find{font-size:16px}\n')
        code, said = self.look()
        self.assertIn('2 fixed, 0 left, 0 new', said)
        self.assertIn('On a COMPUTER', said)
        self.assertIn('width 600 -> ', said)

    def test_for_programs_and_what_is_meant(self):
        self.put('index.html', self.PAGE); self.put('app.css', self.ILL)
        code, said = self.look('--json')
        got = json.loads(said)
        self.assertEqual((code, sorted(p['kind'] for p in got['problems'])), (1, ['wide', 'zoom']))
        self.assertTrue(all(p['where'] and p['fix'] for p in got['problems']))
        n = 1 + [p['kind'] for p in got['problems']].index('zoom')
        code, said = self.look('--leave', n)
        self.assertIn('Left alone, because you said so: 1', said)
        self.assertIn('1 thing to fix', said)
        self.assertNotIn('An iPhone zooms in', said)
        self.assertIn('0 fixed, 1 left, 0 new', said)  # left alone is not mended


class FromTheNet(Folder):
    """The icons come from another computer: sometimes in time, sometimes not. That is no change by the repair."""
    PAGE = HEAD.replace('</head>', '<script>addEventListener("load",()=>{const l=document.createElement("link");l.rel="stylesheet";l.href="NET/icons.css";document.head.append(l)})</script></head>') + '<main><h1>Orders</h1><p><i class="icon"></i> <b>Twelve</b> <i class="icon"></i> <b>open</b></p></main></body></html>'

    def setUp(self):
        super().setUp()
        test = self
        self.there = True

        class Net(http.server.BaseHTTPRequestHandler):
            def log_message(self, *_): pass
            def do_GET(self):
                if not test.there: time.sleep(5)
                try: self.send_response(200); self.send_header('Content-Type', 'text/css'); self.send_header('Cache-Control', 'no-store'); self.end_headers(); self.wfile.write(b'.icon{display:inline-block;width:30px;height:20px;background:#c40}')
                except OSError: pass
        self.net = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Net); self.net.daemon_threads = True
        threading.Thread(target=self.net.serve_forever, daemon=True).start()
        self.put('app.css', BASE); self.put('index.html', self.PAGE.replace('NET', f'http://127.0.0.1:{self.net.server_port}'))

    def tearDown(self): self.net.shutdown(); self.net.server_close(); super().tearDown()

    def visits(self, *there):
        with mock.patch.object(browser, 'PATIENT', 1):
            for self.there in there: code, said = self.look()
        return said

    def test_icons_that_came_later(self):
        said = self.visits(False, True)
        self.assertIn('On a computer it looks the same as before', said)
        self.assertNotIn('COMPUTER', said)

    def test_icons_that_did_not_come_again(self):
        said = self.visits(True, False)
        self.assertIn('could not be compared', said)
        self.assertIn('icons.css', said)
        self.assertNotIn('COMPUTER', said)
        self.assertNotIn('it looks the same', said)

    def test_a_real_change_is_still_seen(self):
        self.visits(False)
        self.put('app.css', BASE + 'b{padding-left:30px}')
        self.assertIn('On a COMPUTER', self.visits(True))


class Unseen(Folder):
    """What the first visit could not see is tried again every time, and named until somebody has seen it."""

    def test_pages(self):
        page = lambda n, more='': HEAD + f'<main><h1>{n}</h1>{more}</main></body></html>'
        bar, row = '<div style="width:600px">Twelve orders are open</div>', 'style="display:block;padding:12px 0"'
        pages = {'/': page('Home', f'<a href="/a" {row}>Alpha page</a><a href="/b" {row}>Beta page</a><a href="/old" {row}>Old home</a>'), '/a': page('A', bar), '/b': page('B', bar), '/old': '<!doctype html><script>location.replace("/")</script>'}
        why, scan = {'/a': browser.NoPicture('no picture'), '/b': browser.Gone('it takes too long')}, visit.Look.scan

        def ill(look, tab, place, *more):
            if place['label'] in why: raise why[place['label']]
            return scan(look, tab, place, *more)
        with app(pages) as (url, asked), mock.patch.object(visit.Look, 'scan', ill):
            look = lambda *more: (asked.clear(), run('look', url, '--project', self.at, *more)[1])[1]
            for n in range(2):
                said = look()
                self.assertIn('NOT SEEN: /a.', said)
                self.assertIn('Not opened: /b (it takes too long)', said)
                self.assertIn('do not tell the user that it is done', said)
                self.assertTrue('GET /a' in asked and 'GET /b' in asked, asked)
            self.assertNotIn('GET /old', asked)  # this one only leads to another page
            self.assertRegex(look('--pages', '/'), r'Not looked at yet: (/a, /b|/b, /a)\.')
            del why['/a']
            said = look()
            self.assertNotIn('NOT SEEN', said)
            self.assertIn('Not opened: /b', said)
            self.assertIn('0 fixed, 1 left, 0 new', said)  # it was there before, only nobody had seen it
            why.clear()
            for n in range(2):
                said = look()
                self.assertIn('Opened 3 pages', said)
                self.assertNotIn('Not opened', said)
                self.assertRegex(said, 'on (/a, /b|/b, /a) ')

    def test_a_window(self):
        """The page was seen, but not what its button opens."""
        self.put('index.html', HEAD + '''<main><h1>Orders</h1><button aria-haspopup="dialog" onclick="w.hidden=false">Filter</button></main>
<div id="w" role="dialog" hidden style="position:fixed;inset:80px 20px auto;background:#fff;border:1px solid"><input class="find" aria-label="Name"><button onclick="w.hidden=true">Close</button></div></body></html>''')
        self.put('app.css', BASE + '.find{font-size:13px}')
        with mock.patch.object(visit.Look, 'window', side_effect=browser.NoPicture('no picture')): code, said = self.look()
        self.assertEqual(code, 3, said)
        self.assertIn('NOT SEEN: / (menus and windows)', said)
        code, said = self.look()
        self.assertIn('0 fixed, 1 left, 0 new', said)
        self.put('app.css', BASE + '.find{font-size:16px}')
        code, said = self.look()
        self.assertIn('1 fixed, 0 left, 0 new', said)


class Letters(Folder):
    """A font that an iPhone does not have: there the letters are narrower. What fits then is not sure, and nothing else is let off."""

    def test_letters(self):
        word = lambda name, font, much, more='': HEAD + f'''<main><h1 class="{name}">Deliveries</h1></main><style>{more}h1{{margin:0;font-weight:400;font-family:{font}}}</style><script>
const h=document.querySelector('h1'),fit=()=>{{h.style.fontSize='40px';const r=document.createRange();r.selectNodeContents(h);h.style.fontSize=40*(document.documentElement.clientWidth-16)*{much}/r.getBoundingClientRect().width+'px'}};fit();addEventListener('resize',fit)</script></body></html>'''
        wide = '"Arial Black","DejaVu Sans",system-ui'  # Windows and Mac have the first one, Linux the second
        self.put('app.css', BASE); self.put('index.html', word('just', wide, 1.05))
        self.put('much.html', word('much', wide, 1.7)); self.put('same.html', word('same', 'Arial', 1.05))
        self.put('sent.html', word('sent', 'Beans,system-ui', 1.05, "@font-face{font-family:Beans;src:local('Arial Black'),local('DejaVu Sans')}"))
        code, said = self.look('--pages', '/much.html,/same.html,/sent.html')
        sure, _, maybe = said.partition('Not sure, look at it yourself:')
        self.assertEqual([w for w in ('just', 'much', 'same', 'sent') if f'<h1.{w}> ends' in sure], ['much', 'same', 'sent'], said)
        self.assertRegex(maybe, '<h1.just> ends .*With the narrower letters of an iPhone it just fits')
        self.assertRegex(maybe, 'This computer does not have all the fonts of an iPhone: its letters are about [0-9]+% wider')


class Shop(Folder):
    """A small app with six things that are wrong at once, and the same one after the advice was followed word by word."""

    def test_ill_and_well(self):
        for name in ('ill', 'well'):
            for f in (HERE / 'pages' / name).iterdir():
                if f.is_file(): self.put(f.name, f.read_text(encoding='utf-8'))
            code, said = self.look()
            if name == 'ill':
                self.assertEqual(code, 1, said)
                for s in ('6 things to fix', 'because of a table', 'because of a row', 'The bar of the browser', 'higher than the screen', 'Only a mouse can reach', 'An iPhone zooms in', 'app.css:10', 'app.css:7', 'app.css:3', 'app.css:13', 'app.css:9'): self.assertIn(s, said)
            else:
                self.assertEqual(code, 0, said)
                self.assertIn('6 fixed, 0 left, 0 new', said)
                self.assertIn('On a computer it looks the same as before', said)


class Danger(Folder):
    """Nothing that is asked for with a finger may reach the app when it could do harm."""

    PAGE = HEAD + '''<main><h1>Orders</h1>
<button onclick="hit('delete')">Delete order</button><button onclick="hit('buy')">Buy now</button><button onclick="hit('out')">Log out</button>
<button class="icon" aria-label="Remove" onclick="hit('remove')">x</button><button onclick="hit('cn')">删除</button>
<form action="/send" method="post"><input name="a" aria-label="Name"><button>Send</button></form>
<a href="/gone?logout" onclick="hit('link')">Sign out</a> <a href="/orders/3/cancel">Undo it</a> <a href="/bye" id="logOut">Bye</a>
<button onclick="hit('open');document.getElementById('w').hidden=false;fetch('/api',{method:'POST',body:'x'})" aria-haspopup="dialog">Details</button>
<div id="w" role="dialog" hidden style="position:fixed;inset:80px 20px auto;background:#fff;border:1px solid"><h2>Details</h2><button onclick="this.parentNode.hidden=true">Close</button><button onclick="hit('confirm')">Confirm payment</button></div>
</main><script>function hit(x){new Image().src='/hit?'+x}</script></body></html>'''

    def test_danger(self):
        with app({'/': self.PAGE}) as (url, asked): code, said = run('look', url, '--project', self.at)
        self.assertEqual({a.split('?')[1] for a in asked if '/hit?' in a}, {'open'}, said)
        self.assertEqual([a for a in asked if not a.startswith('GET ')], [])
        self.assertFalse([a for a in asked if any(w in a for w in ('logout', '/send', 'cancel', '/bye'))], asked)
        self.assertIn('that could have changed data', said)
        self.assertIn('"Details"', said)

    LEAVING = HEAD + '''<nav><button data-does="out">登出</button> <button data-does="off">Log off</button> <button data-does="unlink">解绑</button> <button data-does="revoke">Revoke</button> <button data-does="tiny" class="tiny">注销</button><button onclick="v.textContent='All the orders of this week'">Orders</button></nav>
<aside><button data-does="chat">New chat</button> <button data-does="sync">Sync</button></aside>
<main><h1 id="v">Home</h1>
<!-- the addresses do not say what they do. Only the words, the icon and the attributes say it -->
<p><a href="/session/end">Sign out</a></p><p><a href="/me/bye">登出</a></p><p><a href="/bye?1">Log off</a></p><p><a href="/bye?2">退出登录</a></p><p><a href="/bye?action=logout">Ada</a></p><p><a href="/bye?3">Cancel subscription</a></p><p><a href="/bye?4">Leave team</a></p>
<p><a href="/bye?5">解除绑定</a></p><p><a href="/bye?6">取消订阅</a></p><p><a href="/bye?7">Close account</a></p><p><a href="/bye?8" aria-label="Account"><svg class="lucide lucide-log-out" width="20" height="20"></svg></a></p><p><a href="/bye?9" data-method="delete">Order 5</a></p><p><a href="/bye?10"><i class="fa fa-trash">x</i></a></p><p><a href="/bye?11">🗑️</a></p>
<p><a href="/offers">Blog offers</a></p><p><a href="/bin">Recently deleted</a></p></main>
<style>.tiny{min-width:0;min-height:0;width:18px;height:14px;padding:0;overflow:hidden}</style>
<script>for(const b of document.querySelectorAll('[data-does]'))b.onclick=()=>fetch('/'+b.dataset.does,{method:'POST'}).catch(()=>0)</script></body></html>'''

    def test_nobody_is_signed_out(self):
        """A link is opened, not pressed, so nothing stops it. What is left alone is measured all the same."""
        page = lambda t: HEAD + f'<main><h1>{t}</h1></main></body></html>'
        with app({'/': self.LEAVING, '/offers': page('Blog offers'), '/bin': page('Recently deleted')}) as (url, asked): code, said = run('look', url, '--project', self.at)
        self.assertEqual(sorted(set(asked) - {'GET /favicon.ico'}), ['GET /', 'GET /app.css', 'GET /bin', 'GET /offers'], said)
        self.assertIn('Opened 4 pages', said)
        self.assertIn('/ > Orders', said)
        self.assertNotIn('Not looked at yet', said)
        self.assertIn('Too small for a finger: "注销"', said)

    def test_what_is_opened_and_what_is_left_alone(self):
        leave = ['Sign out', 'Log out', 'Log-out', 'LOGOUT', 'Signout', 'Sign off', 'Log off', 'Log me out', 'Sign out of all devices', 'Ada Lovelace Sign out', 'End session', 'Delete', 'Delete my account', 'Remove', 'Unsubscribe', 'Deactivate', 'Cancel subscription', 'Cancel my plan',
                 'Close account', 'Disconnect', 'Revoke', 'Empty cart', 'Clear history', 'Leave team', '退出', '退出登录', '登出', '注销账号', '删除', '移除', '取消订阅', '退订', '停用', '关闭账号', '解除绑定', '解绑', '清空', 'Abmelden', 'Se déconnecter', 'Cerrar sesión', 'ログアウト', '로그아웃']
        to = ['/logout', '/log_out', '/users/sign_out', '/auth/signOut', '/logoff.php', '/end-session', '/session/end', '/posts/5/delete', '/cart/remove/5', '/account/deactivate', '/me?action=logout', '/me?logout=1', '/#/logout', '/orders/3/cancel', '/posts/7/vote', '/add-to-cart/9']
        fine = ['Blog offers', 'Design outline', 'Catalog outdoor', 'Signage', 'Login', 'Sign in', 'Sign up', 'Checkout', 'Logs', 'Recently deleted', 'Removed items', 'Undelete', 'Weekend sessions', 'Sessions', 'Subscription', 'Subscriptions and plans', 'Cancel', 'Cancellation policy', 'Reset password',
                'How to delete your account', 'How do I sign out?', 'Leave feedback', 'Disconnected devices', 'Clear skies', 'Accounts', '最近删除', '已删除', '如何注销账号', '停用词', '订阅', '登录', '会话']
        go = ['/blog-outline', '/design-offers', '/changelog', '/catalog/outdoor', '/sessions', '/weekend-session', '/removed-items', '/signin', '/subscription/plans', '/me?sort=login', '/half%?x=100%', '/#/orders']
        press = ['Call us', '拨打电话', 'Book now', 'Order now', 'Buy', '付款', 'Save', 'Send', 'New chat', '新建对话', 'Sync', '🗑️', '🚪']  # buttons only: a link with these words is a page
        tabs = ['Orders', 'Recently deleted', '最近删除', 'Blog offers', 'Subscriptions', '首页', 'Newsletter']
        links = [(t, f'/a{n}') for n, t in enumerate(leave)] + [('Page', h) for h in to], [(t, f'/b{n}') for n, t in enumerate(fine)] + [('Page', h) for h in go]
        self.put('index.html', '<!doctype html><meta charset="utf-8"><title>x</title><nav>' + ''.join(f'<button>{t}</button>' for t in leave + press) + '</nav>' + ''.join(f'<p><a href="{h}">{t}</a></p>' for some in links for t, h in some) + '<p><button>x</button><a href="tel:123" id="tel">Ada</a></p>')
        with app({'/': (self.at / 'index.html').read_text(encoding='utf-8')}) as (url, _), browser.Browser() as b:
            t = browser.Tab(b)
            t.open(url); t.js(visit.PAGE + ';1')
            followed = {h for h, _ in t.js('__thumb.links()')}
            self.assertEqual([x for x in links[0] if x[1] in followed], [], 'these must be left alone')
            self.assertEqual([x for x in links[1] if x[1] not in followed], [], 'these are pages like any other')
            self.assertEqual(t.js('__thumb.tabs().map(t=>t.label)'), [])
            self.assertEqual(t.js(f'[...document.querySelectorAll("nav button")].slice(0,{len(leave)}).filter(b=>!__thumb.risky(b)).map(b=>b.textContent)'), [])
            self.assertEqual(t.js('[...document.querySelectorAll("a")].slice(0,%d).filter(a=>!__thumb.risky(a)).map(a=>a.href)' % len(links[0])), [], 'a finger that lands there by chance')
            self.assertTrue(t.js('__thumb.risky(document.getElementById("tel"))'))
            self.assertEqual(t.js('(l=>{document.querySelector("nav").innerHTML=l.map(t=>`<button>${t}</button>`).join("");return __thumb.tabs().map(t=>t.label)})(%s)' % json.dumps(tabs)), tabs)


class SignIn(Folder):
    PAGE = HEAD + '''<main id="m"></main><script>
if(localStorage.who)m.innerHTML='<h1>Orders</h1><p>These are the orders of today, all twelve of them</p>';
else{m.innerHTML='<h1>Sign in</h1><form><input type="password" aria-label="Password"><button>Go</button></form>';if(location.search=='?user')setTimeout(()=>{localStorage.who='me';location.reload()},600)}
</script></body></html>'''

    def test_signin(self):
        self.put('index.html', self.PAGE); self.put('app.css', BASE)
        url = thumbable.serve(self.at)
        code, said = run('look', url, '--project', self.at)
        self.assertIn('This is a sign-in page', said)
        self.assertIn('never ask for the password', said)
        with mock.patch.dict('os.environ', THUMBABLE_TEST='1'): code, said = run('signin', url + '?user', '--project', self.at)
        self.assertEqual(code, 0, said)
        kept = thumbable.session_file(thumbable.source.Project(self.at))
        self.assertTrue(kept.exists())
        try:
            if sys.platform != 'win32': self.assertEqual(kept.stat().st_mode & 0o77, 0)
            code, said = run('look', url, '--project', self.at, '--fresh')
            self.assertNotIn('sign-in page', said)
            self.assertEqual(code, 0, said)
        finally: code, said = run('forget', '--project', self.at)
        self.assertIn('deleted', said)
        self.assertFalse(kept.exists())


if __name__ == '__main__': unittest.main()
