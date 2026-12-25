"""Open the pages the way a phone does, on several screen sizes, tap what can be opened, and measure what does not work."""
import json
import re
import threading
import time
import urllib.parse
from pathlib import Path

from browser import Browser, Gone, NoPicture, Tab  # noqa: F401 (Browser is used by thumbable.py)

HERE = Path(__file__).resolve().parent
PAGE = (HERE / 'page.js').read_text(encoding='utf-8')
MENUS = 'menus and windows'  # in the list of what nobody has seen
WORDS = 'document.body.innerText.replace(/\\s+/g," ").slice(0,4000)'

# What Safari on an iPhone leaves for the page. `tall` is the height when the bars of the browser are away: 100vh.
SIZES = [dict(id='usual', name='a usual phone', w=390, h=664, tall=746), dict(id='small', name='a small phone', w=320, h=510, tall=592),
         dict(id='large', name='a large phone', w=430, h=739, tall=821), dict(id='sideways', name='a phone held sideways', w=750, h=342, tall=390)]
DESK = (1280, 800)
KEYBOARD = 336  # the part of the screen that the keyboard of an iPhone takes

NAMES = {'font-size': ('font-size', 'font'), 'overflow-x': ('overflow-x', 'overflow'), 'overflow-y': ('overflow-y', 'overflow'), 'padding': ('padding', 'padding-block', 'padding-top', 'padding-bottom', 'padding-inline'), 'flex-wrap': ('flex-wrap', 'flex-flow'), 'top': ('top', 'inset', 'inset-block', 'inset-block-start'),
         'left': ('left', 'inset', 'inset-inline', 'inset-inline-start'), 'right': ('right', 'inset', 'inset-inline', 'inset-inline-end'), 'bottom': ('bottom', 'inset', 'inset-block', 'inset-block-end'), 'margin': ('margin', 'margin-inline', 'margin-left', 'margin-right'), 'grid-template-columns': ('grid-template-columns', 'grid-template', 'grid'), 'white-space': ('white-space', 'white-space-collapse', 'text-wrap')}
NOTHING = re.compile(r'(0(px|r?em|%)?|auto|none|normal|static|initial|visible|100%)(\s+(0(px|r?em|%)?|auto))*(\s*!important)?')  # a value that makes nothing too large
PASSED = ('font-size', 'white-space', 'line-height')  # what an element has from its parents


def plain(selector):
    selector = re.sub(r'\._([\w-]+?)_[\w-]{5}_\d+|\.[\w-]+?-module__[\w-]+?__([\w-]+)|\.[A-Za-z][\w-]*?_([\w-]+?)__(?=[\w-]*[A-Z\d])[\w-]{5}(?![\w-])', lambda m: '.' + (m[1] or m[2] or m[3]), selector)  # CSS modules
    return re.sub(r'\.svelte-[\w-]+|\.s-[\w-]{10,}|\[data-v-[\w-]+\]|:where\(\.astro-[\w-]+\)|\[data-astro-cid-[\w-]+\]', '', selector)


def full(rule):
    """The whole selector, also when the rule is written inside another one."""
    text = rule['selectorList']['text']
    for up in rule.get('nestingSelectors') or []: text = text.replace('&', up) if '&' in text else f'{up} {text}'
    return text


class Look:
    """One visit to the whole app."""

    def __init__(self, browser, project, say=lambda s: None, session=None, keep=None, sizes=None):
        self.b, self.project, self.say, self.keep, self.session = browser, project, say, keep, session
        self.sizes = sizes or SIZES
        self.contexts = dict(phone=browser.context(), desk=browser.context())
        self.lock, self.opened, self.pressed, self.unseen, self.missed, self.blocked, self.sheets = threading.Lock(), set(), {}, [], [], [], {}
        self.tw = bool(project.facts()['tailwind'])
        self.wanted = set()  # pictures that the last visit has
        self.absent = {}  # page -> what did not come from another computer in the first visit, so that the two can be compared

    # ------------------------------------------------------------ tabs

    def tab(self, kind):
        t = Tab(self.b, self.contexts[kind], (self.sizes[0]['w'], self.sizes[0]['h']) if kind == 'phone' else DESK, phone=kind == 'phone')
        t.kind, t.css, t.now, t.known = kind, {}, self.sizes[0], {}  # known: the lines that are behind the elements of this page
        t.on['CSS.styleSheetAdded'] = lambda p: t.css.__setitem__(p['header']['styleSheetId'], p['header'])
        t.ask('CSS.disable'); t.ask('CSS.enable')
        t.ask('Page.addScriptToEvaluateOnNewDocument', source=PAGE + ';window.open=()=>null;')
        if self.session:
            if self.session.get('cookies'): t.ask('Network.setCookies', cookies=self.session['cookies'])
            t.ask('Page.addScriptToEvaluateOnNewDocument', source='(()=>{const s=%s[location.origin];if(!s||sessionStorage.__thumb)return;for(const[k,v]of s.local)if(localStorage.getItem(k)===null)localStorage.setItem(k,v);for(const[k,v]of s.session)sessionStorage.setItem(k,v);sessionStorage.__thumb=1})()' % json.dumps(self.session.get('storage', {})))
        return t

    def go(self, tab, place, bars=False):
        """Open a place: an address, and perhaps a button in the menu of a page that has only one address."""
        tab.css.clear(); tab.known.clear()
        if tab.phone and tab.size != (tab.now['w'], tab.now['h']): tab.resize(tab.now['w'], tab.now['h'])
        tab.open(place['url'])
        if not tab.js('!!window.__thumb'): tab.js(PAGE + ';1')
        tab.js('__thumb.through()'); tab.settle(2)
        if place.get('tab'): self.press_tab(tab, place)
        if bars: tab.js(f'__thumb.bars({tab.now["tall"]})')

    def press_tab(self, tab, place):
        i = tab.js(f'__thumb.named({json.dumps(place["tab"]["key"])},{json.dumps(place["tab"]["label"])})')
        p = i is not None and tab.js(f'__thumb.spot({i})')
        if not p or not tab.js(f'__thumb.hit({i},{p[0]},{p[1]})'): raise Gone('the button is not there')
        was = tab.js(WORDS)
        tab.tap(*p) if tab.phone else tab.click(*p)
        tab.listen(.15); tab.settle(4)
        if tab.js(WORDS) == was: raise Gone('nothing changes')

    def resize(self, tab, size, tall=False):
        """Turn the phone, or take another one."""
        tab.now = size
        tab.resize(size['w'], size['tall'] if tall else size['h'])
        tab.js('__thumb.rest()')
        if tab.flying: tab.settle(1.5, .06)  # another size may need other pictures

    # ------------------------------------------------------------ one place

    def desk(self, tab, place):
        """The same place on a computer: to tell what only goes wrong on a phone, and later whether the repair changed it."""
        without = [u + '*' for u in self.absent.get(place['label'], [])]
        if without or getattr(tab, 'without', None): tab.ask('Network.setBlockedURLs', urls=without); tab.without = without
        self.go(tab, place)
        got = tab.js('({m:__thumb.measure(null),map:__thumb.map(),where:[location.pathname+location.search+(/^#!?\\//.test(location.hash)?location.hash:""),document.title,location.origin],links:__thumb.links(),facts:__thumb.facts()})')
        m = got['m']
        out = dict(map=got['map'], links=got['links'], facts=got['facts'], where=got['where'], status=tab.status, cut={(x['key'], x['side']) for x in m['cut']}, over={(x['key'], x['other']['key']) for x in m['over']}, squeezed={x['key'] for x in m['squeezed']}, seen=set(m.get('seen') or []), missing=tab.missing(), wide=bool(m['wide']), shots={}, sizes={})
        if self.keep:
            tab.js('__thumb.calm()')
            w, h = tab.js('__thumb.tall()')
            w, h = DESK[0], min(2600, max(DESK[1], h))
            try: out['shot'], out['size'] = self.keep(tab.shot(clip=(0, 0, w, h), scale=.75, fmt='webp', quality=78, beyond=h > DESK[1]), 'desk'), [w, h]
            except NoPicture: pass
            tab.js('__thumb.free()')
        return out

    def scan(self, tab, place, desk, last=False):
        """One place on every phone. `found` is what is wrong, with the line of code that is behind it."""
        first, cache, out, later = self.sizes[0], tab.known, dict(place=place, found=[], shots={}, popups=[], blind=[], small={}, maps={}), []
        still = False  # a page without scripts does not care how its window got this size
        for size in self.sizes[1:]:
            try: self.fresh(tab, place, size, still)
            except Gone:
                if not place.get('tab'): raise
                later.append(size); continue  # the button in the menu is not there on this phone
            still = self.look(tab, out, size, desk, cache)
        self.fresh(tab, place, first, still)
        got = tab.js('({where:[location.pathname+location.search+(/^#!?\\//.test(location.hash)?location.hash:""),document.title,location.origin],links:__thumb.links(),tabs:__thumb.tabs(),facts:__thumb.facts()})')
        out.update(path=got['where'][0], title=got['where'][1], origin=got['where'][2], status=tab.status, links=got['links'], tabs=[] if place.get('tab') else got['tabs'], facts=got['facts'])
        meta = got['facts']['meta']
        for k, on in (('missing', meta['missing'] or meta.get('fixed')), ('locked', meta.get('locked') and not meta['missing'])):
            if on: out['found'].append(dict(kind='viewport', sub=k, key='head', tag='meta', cls='', name='meta', says='', size=first['id'], state='page', rect=None, sure=True, content=meta['content']))
        self.judge(tab, out, self.measure(tab), first, 'page', desk, cache, meta)
        if meta.get('cover'): self.notch(tab, out, cache); self.fresh(tab, place, first, still)
        self.mouse(tab, out, place, cache)  # what only a mouse can reach
        self.screen(tab, out, first, cache, place)  # the bars of the browser, and the picture
        for size in later:
            self.resize(tab, size)
            self.look(tab, out, size, desk, cache)
        if later: self.go(tab, place, True)
        self.popups(tab, out, place, meta)  # menus and windows
        return out

    def fresh(self, tab, place, size, still=False):
        """Open the place on this phone. Many pages look at the size of the screen only once, when they are opened."""
        if still: tab.js('__thumb.unbars()'); self.resize(tab, size); return
        tab.now = size
        self.go(tab, place)

    def look(self, tab, out, size, desk, cache):
        """The layout on one phone, and a picture of it. Says whether the page is without scripts."""
        meta, still = tab.js('[__thumb.meta(),!document.scripts.length]')
        out.setdefault('path', tab.js('location.pathname'))
        self.judge(tab, out, self.measure(tab), size, 'page', desk, cache, meta)
        self.screen(tab, out, size, cache, out['place'])
        return still

    def measure(self, tab):
        """The layout, measured twice: what is only there for a moment, while something is still loading, is no fault."""
        m = tab.js('__thumb.measure(null)', wait=60)
        if not any(m[k] for k in ('wide', 'cut', 'squeezed', 'over', 'covered')): return m
        tab.listen(.35)
        n = tab.js('__thumb.measure(null)', wait=60)
        for k in ('cut', 'squeezed', 'over', 'covered'):
            was = {sig(x) for x in m[k]}
            n[k] = [x for x in n[k] if sig(x) in was]
        if not m['wide']: n['wide'] = []
        return self.letters(tab, n)

    def letters(self, tab, m, what='null'):
        """Would it be the same with the letters of an iPhone? They may be narrower than the ones that this computer has. What fits then is marked, because here nobody can be sure of it."""
        if not m or not any(m.get(k) for k in ('wide', 'cut', 'squeezed', 'over')): return m
        n = tab.js(f'__thumb.again({what})', wait=60)
        if not n: return m
        for k in ('cut', 'squeezed', 'over'):
            still, seen = {sig(x) for x in n[k]}, {sig(x) for x in m[k]}
            moved = {x.get('by') for x in n[k] if sig(x) not in seen}  # with narrower letters it is another button that is cut off
            for x in m[k]: x['letters'] = sig(x) not in still and x.get('by') not in moved
        was, now = ({c['key'] for w in x.get('wide', []) for c in w['causes']} for x in (m, n))
        for w in m.get('wide', []):
            for c in w['causes']: c['letters'] = c['key'] not in now and now <= was
        return m

    def add(self, tab, out, f, size, state, cache, look=()):
        """Keep one finding, with the line of code that is behind it. `look` = where to look: (element, properties)."""
        f.update(size=size['id'], state=state)
        f.setdefault('sure', True)
        f['tw'] = self.tw
        for i, props in look:
            for p in props:
                k = (i, p)
                if k not in cache: cache[k] = self.cause(tab, f'__thumb.els[{i}]', p)
                if cache[k] and not cache[k].get('native') and not (p not in ('font-size', 'overflow-x', 'overflow-y', 'opacity', 'visibility', 'display') and NOTHING.fullmatch(cache[k]['value'])): f['cause'] = cache[k]; break
            if f.get('cause'): break
        i = look[0][0] if look else f['id']
        for n in dict.fromkeys((i, f['id'])):
            if ('about', n) not in cache: cache['about', n] = dict(tab.js(f'__thumb.about({n})'), page=out['path'])
        f['about'], f['at'] = cache['about', i], cache['about', f['id']]
        out['found'].append(f)

    def judge(self, tab, out, m, size, state, desk, cache, meta):
        """From what was measured to what is wrong."""
        if not m: return
        popup = state != 'page'
        for w in m.get('wide', []):
            for c in w['causes']:
                look = {'grid': [(c['id'], ('grid-template-columns', 'display'))], 'row': [(c['id'], ('flex-wrap', 'width', 'min-width', 'display'))], 'nowrap': [(c['id'], ('white-space',))], 'word': [(c['id'], ('overflow-wrap', 'font-size'))], 'media': [(c['id'], ('width', 'min-width'))],
                        'placed': [(c['id'], ('left', 'right', 'width', 'transform', 'position'))], 'table': [(c['id'], ('min-width', 'width'))], 'code': [(c['id'], ('overflow-x', 'white-space'))]}.get(c['why'], [(c['id'], ('min-width', 'width', 'margin', 'padding'))])
                if c.get('fix') and c['fix']['css'] == {'min-width': '0'}: look = [(c['fix']['on'], ('min-width',))]  # the line to change is not the line that is too wide
                f = dict(c, kind='wide', extra=w['extra'], lane=w['lane'], vw=m['w'], sure=(c['over'] > 1 or w['extra'] > 1) and not c.get('letters'))
                self.add(tab, out, f, size, state, cache, look)
        for t in m['cut']:
            if t['pane'] and not (desk and t['key'] in desk['seen']): continue  # a computer does not show it either: it waits for its turn
            f = dict(t, kind='cut', too=not popup and bool(desk) and (t['key'], t['side']) in desk['cut'])
            f['sure'] = not f['too'] and not t['pane'] and not t.get('letters')
            self.add(tab, out, f, size, state, cache, [(t['byId'] if t['byId'] is not None else t['id'], ('height', 'max-height', 'width', 'white-space', 'overflow-x', 'overflow-y') if t['byId'] is not None else ('left', 'right', 'margin', 'width', 'min-width', 'white-space') if t['side'] in ('left', 'right') else ('top', 'bottom', 'height'))])
        for t in m['squeezed']:
            f = dict(t, kind='squeezed', too=not popup and bool(desk) and t['key'] in desk['squeezed'])
            f['sure'] = not f['too'] and not t.get('letters')
            on = (t['fix'] or {}).get('on', t['id'])
            self.add(tab, out, f, size, state, cache, [(on, ('grid-template-columns', 'flex-wrap', 'display', 'column-count'))])
        for t in m['over']:
            f = dict(t, kind='over', too=not popup and bool(desk) and (t['key'], t['other']['key']) in desk['over'])
            f['sure'] = not popup and not f['too'] and not t.get('letters')
            self.add(tab, out, f, size, state, cache, [(t['lid']['id'], ('position',))] if t['lid'] else [(t['id'], ('margin', 'height', 'line-height', 'width')), (t['other']['id'], ('margin', 'height'))])
        for t in m['targets']['small']:
            if t['tight'] or t['tiny']: self.add(tab, out, dict(t, kind='small', size_=t['size']), size, state, cache, [(t['id'], ('height', 'width', 'padding', 'min-height', 'font-size'))])
            else: out['small'].setdefault(t['key'], dict(says=t['says'] or t['name'], size=t['size'], w=size['id']))
        for t in m['fields']: self.add(tab, out, dict(t, kind='zoom', then=bool(meta.get('one'))), size, state, cache, [(t['id'], ('font-size',))])
        for t in m.get('covered', []):
            if t.get('pop'): self.add(tab, out, dict(t, kind='covered'), size, state, cache, [(t['bar']['id'], ('z-index', 'position'))]); continue
            bar = t['bar']['id']
            look = [(t['inner'], ('padding',))] if t['inner'] is not None else [(bar, ('height', 'padding', 'bottom' if t['end'] else 'top', 'position'))]
            self.add(tab, out, dict(t, kind='covered', sure=t['wide']), size, state, cache, look)

    def notch(self, tab, out, cache):
        """Only for pages that ask for the whole screen: is something under the notch or under the line at the bottom?"""
        for size, side, box, insets in ((dict(self.sizes[0], id='usual'), 'bottom', (390, 844 - 59), dict(bottom=34)), (dict(self.sizes[-1], id='sideways'), 'left', (844, 370), dict(left=59, right=59, bottom=21))):
            if not tab.insets(**insets): return
            tab.resize(*box); tab.listen(.1); tab.settle(1, .06)
            sides = ('bottom',) if side == 'bottom' else ('left', 'right')
            for s in sides:
                for f in tab.js(f'__thumb.safe("{s}",{insets[s]})')[:6]: self.add(tab, out, dict(f, kind='safe', wide=box[0]), size, 'page', cache, [(f['id'], ('padding', 'bottom' if s == 'bottom' else s, 'height', 'position'))])
        tab.insets()

    # ------------------------------------------------------------ what a finger cannot do

    def mouse(self, tab, out, place, cache):
        size, tapped = self.sizes[0], False
        for h in tab.js('__thumb.hovers()'):
            press, f = h['press'], dict(h, kind='hover', sure=bool(h['some']) and not h['twin'])
            if h['mouse']: f['how'] = 'never'
            elif not press: f['how'] = 'hidden'
            elif press['link']: f['how'], f['leads'] = 'leaves', press['link']
            elif press['risky']: f['how'], f['sure'] = 'hidden', False
            else:
                got = self.try_tap(tab, place, press['id'], lambda: tab.js(f'__thumb.isShown({h["id"]})'))
                tapped = True
                if got == 'lost': break
                if got: continue
                f['how'] = 'nothing'
            self.add(tab, out, f, size, 'page', cache, [(h['id'], ('opacity', 'visibility', 'display', 'max-height', 'transform'))])
        for h in tab.js('__thumb.scripted()'):
            p = tab.js(f'__thumb.spot({h["id"]})')
            if not p: continue
            away = tab.js(f'__thumb.away({h["id"]})')
            tab.hover(*away); tab.listen(.05); tab.js('__thumb.remember()')
            tab.hover(*p); tab.listen(.25); tab.settle(1.5, .1)
            got = tab.js('window.__thumb&&__thumb.was?__thumb.fresh():null')
            tapped = True
            if not got or got['moved']: self.go(tab, place); break
            if not got['ids'] or not (got['controls'] or len(got['text']) > 2): continue
            tab.hover(*away); tab.listen(.3); tab.settle(1, .1)
            if tab.js(f'__thumb.still({got["ids"]})'): continue  # it stays, so it was not the mouse that keeps it open
            press, f = h['press'], dict(h, kind='hover', sure=got['controls'], some=int(got['controls']), text=got['text'], controls=[], twin=False, selector='', mouse=False, count=1, script=True, **{'from': h})
            f['from'] = {k: h[k] for k in ('name', 'says', 'id')}
            if press['link']: f['how'], f['leads'] = 'leaves', press['link']
            elif press['risky']: continue
            else:
                ok = self.try_tap(tab, place, press['id'], lambda: bool((tab.js('window.__thumb&&__thumb.was?__thumb.fresh():null') or {}).get('ids')))
                if ok == 'lost': break
                if ok: continue
                f['how'] = 'nothing'
            self.add(tab, out, f, size, 'page', cache)
        if tapped: self.go(tab, place)

    def try_tap(self, tab, place, i, seen):
        """Tap, and see whether it appears. 'lost' if the page went away."""
        p = tab.js(f'__thumb.spot({i})')
        if not p or not tab.js(f'__thumb.hit({i},{p[0]},{p[1]})') or tab.js(f'__thumb.riskyAt({p[0]},{p[1]})'): return True  # not tried, so nothing is said about it
        here = tab.js('location.href')
        tab.guard(True)
        try:
            tab.js('__thumb.remember()')
            tab.tap(*p)
            for _ in range(4):
                tab.listen(.15); tab.settle(1, .08)
                if tab.js('location.href') != here or not tab.js('!!window.__thumb'): return 'lost'
                if seen(): return True
            return False
        except Gone: return 'lost'
        finally:
            try:
                tab.guard(False)
                if tab.js('location.href') == here: tab.tap(2, tab.size[1] - 2) if not tab.js(f'__thumb.riskyAt(2,{tab.size[1] - 2})') else None; tab.listen(.1)
            except Gone: pass

    # ------------------------------------------------------------ the bars of the browser, and pictures

    def screen(self, tab, out, size, cache, place):
        """First as the author sees it: the bars are away, and 100vh is what is on the screen. Then with the bars."""
        def keep():
            out['maps'][size['id']] = tab.js('__thumb.map(true)')[:900]
            self.picture(tab, out, 'page', size)
        found = lambda: any(f['size'] == size['id'] for f in out['found'])
        tab.js(f'__thumb.bars({size["tall"]})')
        early = size is self.sizes[0] or found() or (place['label'], size['id'], 'page') in self.wanted
        if early: keep()  # before anything else changes the page: some close their menus when the window changes
        tab.js('__thumb.unbars()')
        self.resize(tab, size, tall=True)
        seen = tab.js('__thumb.inView()')
        self.resize(tab, size)
        tab.js(f'__thumb.bars({size["tall"]})')
        short = {f['key'] for f in out['found'] if f['kind'] == 'cut' and f['size'] == size['id'] and f['side'] == 'bottom'}  # too long without the bars as well
        for f in tab.js(f'__thumb.sunk({json.dumps(seen)})'):
            if f['key'] in short: continue
            f['why'].update(zip(('file', 'line'), self.written(f['why'])), selector=plain(f['why']['selector']))
            self.add(tab, out, dict(f, kind='bars'), size, 'page', cache, [(f['why']['on'], ())])
        if not early and found(): keep()

    def written(self, why):
        """The line where a height in vh is written."""
        if why['inline']: return None, None
        hint = self.project.named(why['href']) if why['href'] else None
        with self.lock: return self.project.declared(plain(why['selector']), why['prop'], why['value'], hint) or (None, None)

    def picture(self, tab, out, state, size):
        """The page as one long picture, and what is fixed to the screen as another one that lies on it."""
        if not self.keep: return
        try:
            n = tab.js('__thumb.layer("page")') if state == 'page' else tab.js('__thumb.calm().then(()=>0)')
            w, h = tab.js('__thumb.tall()') if state == 'page' else (size['w'], size['h'])
            w, h = min(int(w), int(size['w'] * 2.4)), min(int(h), 3600)
            x, y = (0, 0) if state == 'page' else tab.js('[scrollX,scrollY]')
            pic = dict(w=w, h=h, page=self.keep(tab.shot(clip=(x, y, w, h), fmt='webp', quality=80, beyond=w > size['w'] or h > size['h']), size['id']))
            if n:
                tab.js('__thumb.layer("bars")'); tab.clear(True)
                try: pic['bars'] = self.keep(tab.shot(fmt='webp', quality=80), size['id'] + '-bars')
                finally: tab.clear(False)
            out['shots'][f'{size["id"]}|{state}'] = pic
        except NoPicture: out['blind'].append(f'{size["name"]}, {state}')
        finally:
            try: tab.js('__thumb.free()')
            except Gone: pass

    # ------------------------------------------------------------ menus and windows

    def popups(self, tab, out, place, meta):
        first = self.sizes[0]
        todo = []
        for o in tab.js(f'__thumb.openers({json.dumps(place.get("press"))})'):
            with self.lock:
                same = (o['label'], o['key'], '' if o['shared'] else place['label'])
                if same in self.opened: continue
                self.opened.add(same)
                self.pressed.setdefault(place['label'], set()).add(same)
            todo.append(o)
        for o in todo[:9]:
            try:
                i = tab.js(f'__thumb.find({json.dumps(o["key"])})')
                p = i is not None and tab.js(f'__thumb.spot({i})')
                if not p or not tab.js(f'__thumb.hit({i},{p[0]},{p[1]})') or o['score'] < 5 and tab.js(f'__thumb.riskyAt({p[0]},{p[1]})'): continue  # something else lies on it, and nobody knows what that would do. 5: asked for with --press
                tab.guard(True)
                tab.js('__thumb.remember()')
                tab.tap(*p)
                got = None
                for _ in range(3):
                    tab.listen(.15); tab.settle(2.5, .12)
                    got = tab.js('window.__thumb && __thumb.was ? __thumb.fresh() : null')
                    if got is None or got['ids'] or got['moved']: break
                if got is None or got['moved']: self.go(tab, place, True); continue  # it went to another page
                if not got['ids']: continue
                self.window(tab, out, place, meta, o, i, got)
            except Gone as e:
                if isinstance(e, NoPicture) and MENUS not in out['blind']: out['blind'].append(MENUS)
                try: self.go(tab, place, True)
                except Gone: break
            finally:
                try: tab.guard(False)
                except Gone: pass
        if tab.blocked:
            with self.lock: self.blocked += tab.blocked
            tab.blocked = []
        tab.now = first

    def window(self, tab, out, place, meta, o, opener, got):
        """Something has opened. Does it fit, can everything in it be reached, and can it be closed?"""
        first, state, cache, ids = self.sizes[0], 'popup:' + o['label'], {}, json.dumps(got['ids'])
        out['popups'].append(o['label'])
        count = len(out['found'])
        tab.js(f'__thumb.bars({first["tall"]})')  # a style that came with it
        for size in self.sizes:
            if size is not first:
                self.resize(tab, size)
                tab.js(f'__thumb.bars({size["tall"]})')
                if not tab.js(f'__thumb.still({ids})'): continue
            w = tab.js(f'__thumb.popup({ids})')
            if not w: continue
            m = self.letters(tab, tab.js(f'__thumb.measure({ids},true)', wait=60), f'{ids},true')
            if m and got['floats']:
                beyond = [t for t in m['cut'] if t['side'] in ('bottom', 'top') and t['by'] != 'x']
                if w['tall'] > size['h'] - 8 and any(t['fixed'] or t['by'] for t in beyond):  # one thing to say, not ten
                    lost = [t for t in beyond]
                    m['cut'] = [t for t in m['cut'] if t not in beyond]
                    good = [t['says'] for t in lost if t['control'] and t['says']]
                    self.add(tab, out, dict(w['panel'], kind='tall', says=o['label'], tall=w['tall'], high=size['h'], lost=(good or [t['says'] for t in lost if t['says']])[:4], n=len(lost), side=lost[0]['side']), size, state, cache, [(w['panel']['id'], ('max-height', 'height', 'overflow-y'))])
            self.judge(tab, out, m, size, state, None, cache, meta)
            if w['typed'] and w['cover'] and w['fixed'] and not w['rolls'] and size['id'] in ('usual', 'small') and w['tall'] > size['h'] - KEYBOARD and w['submit'] and not any(f['kind'] == 'tall' and f['size'] == size['id'] for f in out['found'][count:]):
                self.add(tab, out, dict(w['panel'], kind='keyboard', says=o['label'], tall=w['tall'], left=size['h'] - KEYBOARD, submit=w['submit'], sure=False), size, state, cache, [(w['panel']['id'], ('max-height', 'height', 'overflow-y'))])
            if size is first or any(f['size'] == size['id'] for f in out['found'][count:]) or (place['label'], size['id'], state) in self.wanted: self.picture(tab, out, state, size)
        self.resize(tab, first); tab.js(f'__thumb.bars({first["tall"]})')
        w = tab.js(f'__thumb.popup({ids})')
        if not w: self.go(tab, place, True); return
        closed = lambda: (tab.listen(.25), tab.settle(1.2, .1)) and not tab.js(f'window.__thumb?__thumb.isShown({w["panel"]["id"]}):false')
        if w['cover']:
            how = None
            for c in [c for c in w['closers'] if not c['lost']][:2]:
                x, y = c['rect'][0] + c['rect'][2] / 2, c['rect'][1] + c['rect'][3] / 2
                p = tab.js(f'__thumb.spot({c["id"]})') or (x, y)
                tab.tap(*p)
                if closed(): how = 'button'; break
            if not how:
                p = tab.js(f'__thumb.outside({w["panel"]["id"]})')
                if p and not tab.js(f'__thumb.riskyAt({p[0]},{p[1]})'):
                    tab.tap(*p)
                    if closed(): how = 'outside'
            if not how and tab.js(f'(()=>{{const p=__thumb.spot({opener});return !!p&&__thumb.hit({opener},p[0],p[1])}})()'):
                if tab.js(f'__thumb.risky(__thumb.els[{opener}])') and o['score'] < 5: w['ends'] = True  # "Edit" says "Save" now
                else:
                    tab.tap(*tab.js(f'__thumb.spot({opener})'))
                    if closed(): how = 'again'
            if not how:
                tab.key('Escape', 27)
                how = 'escape' if closed() else 'none'
            if how == 'escape' or how == 'none' and not w['ends']:
                far = [c['says'] for c in w['closers'] if c['lost']]
                if not any(f['kind'] == 'tall' and f['size'] == 'usual' for f in out['found'][count:]): self.add(tab, out, dict(w['panel'], kind='stuck', says=o['label'], how=how, far=far[:2], sure=how == 'escape' and not w['ends'] or bool(far)), first, state, cache, [(w['panel']['id'], ('position', 'height'))])
        else:
            tab.key('Escape', 27); tab.listen(.15)
        if not tab.js('!!window.__thumb') or tab.js(f'__thumb.still({ids})'): self.go(tab, place, True)

    # ------------------------------------------------------------ which line of CSS does it

    def cause(self, tab, el, prop):
        """The declaration that wins, as the browser sees it."""
        node = tab.node(el)
        if not node: return None
        try: got = tab.ask('CSS.getMatchedStylesForNode', nodeId=node)
        except Gone: return None
        want = NAMES.get(prop, (prop,))
        levels = [(got.get('attributesStyle'), got.get('matchedCSSRules', []), got.get('inlineStyle'))]
        if prop in PASSED: levels += [(None, x.get('matchedCSSRules', []), x.get('inlineStyle')) for x in got.get('inherited', [])]
        for up, (attrs, rules, inline) in enumerate(levels):
            best = None
            for style, rule in [(attrs, None)] + [(m['rule']['style'], m['rule']) for m in rules] + [(inline, None)]:
                for p in (style or {}).get('cssProperties', []):
                    if p['name'] not in want or p.get('disabled') or p.get('parsedOk') is False or not p.get('value') or 'range' not in p and style is not attrs and (rule or {}).get('origin') != 'user-agent' and p.get('text') is None: continue
                    if best and best[0].get('important') and not p.get('important'): continue
                    best = (p, rule, style is inline, style is attrs)
            if not best or best[0]['value'].lower() in ('inherit', 'unset'): continue
            p, rule, inlined, attribute = best
            if rule and rule['origin'] == 'user-agent': return dict(native=True, prop=p['name'], value=p['value'], up=up)
            out = dict(prop=p['name'], value=p['value'].replace(' !important', ''), up=up, inline=inlined, attribute=attribute, selector='')
            if rule:
                out['selector'] = plain(full(rule))  # without marks that a compiler has added
                out['media'] = [m.get('text', '') for m in rule.get('media', []) if m.get('text')]
                out['file'], out['line'] = self.locate(tab, rule, p)
            return out
        return None

    def locate(self, tab, rule, p):
        h, r = tab.css.get(rule.get('styleSheetId'), {}), p.get('range') or rule['style'].get('range')
        prop, value = p['name'], p['value'].replace('!important', '').strip()
        line = h.get('startLine', 0) * bool(h.get('isInline')) + r['startLine'] if r else None
        if h.get('sourceMapURL') and r:
            url = h['sourceMapURL'] if h['sourceMapURL'].startswith('data:') else urllib.parse.urljoin(h.get('sourceURL', ''), h['sourceMapURL'])
            with self.lock: file, at = self.project.mapped(url, r['startLine'], r['startColumn'], self.fetch)
            if file: return file, at
        hint = self.project.named(h.get('sourceURL')) if h.get('sourceURL') else None
        if h.get('isInline') and h.get('ownerNode'):
            if h['ownerNode'] not in self.sheets:
                try: attrs = tab.ask('DOM.describeNode', backendNodeId=h['ownerNode'])['node'].get('attributes', [])
                except Gone: attrs = []
                own = dict(zip(attrs[::2], attrs[1::2]))
                self.sheets[h['ownerNode']] = own.get('data-vite-dev-id') or own.get('data-href') or own.get('data-n-href') or ''
            if self.sheets[h['ownerNode']]: hint, line = self.project.named(self.sheets[h['ownerNode']]), r and r['startLine']
        name = plain(full(rule))
        with self.lock: got = self.project.declared(name, prop, value, hint, line + 1 if line is not None else None)
        return got or (None, None)

    def fetch(self, url):
        import urllib.request
        if not local(url): raise OSError('not on this computer')
        return urllib.request.build_opener(urllib.request.ProxyHandler({})).open(url, timeout=5).read()

    # ------------------------------------------------------------ all pages, several at once

    def renew(self, tabs, label=None):
        for t in tabs: t.close()
        with self.lock: self.opened -= self.pressed.pop(label, set())
        return self.tab('phone'), self.tab('desk')

    def tour(self, url, most=12, pages=(), workers=3, press=None, again=(), known=(), more=False):
        """Every page that can be reached. Returns the pages in the order they were found, and the ones left out. again = the places of the last visit: then only these, and what is new is only named, unless `more` is wanted. known = what turned out to be no page."""
        origin = urllib.parse.urlparse(url)
        base = f'{origin.scheme}://{origin.netloc}'
        queue, later, seen, kinds, results, failed, busy = [], [], {k: None for k in known}, {}, {}, {}, [0]
        gate = threading.Condition()

        def add(place, label, sure=False):
            place['label'] = label
            key = re.sub(r'/index\.html?$', '/', re.sub(r'#!?/$', '', label))
            shape = re.sub(r'(?<=/)(\d+|[0-9a-f]{8}-[0-9a-f-]{20,}|[0-9a-f]{16,}|[\w-]*\d{4,}[\w-]*)(?=/|$|\?)', ':id', label.split('?')[0])
            parent = shape.rsplit('/', 1)[0]
            if key in seen or not sure and (kinds.get(shape) or parent.count('/') and kinds.get('in ' + parent, 0) >= 3): return
            seen[key] = place
            kinds[shape] = kinds.get(shape, 0) + 1
            kinds['in ' + parent] = kinds.get('in ' + parent, 0) + 1
            (later if again and not sure and not more else queue).append(place)

        add(dict(url=url, press=press), short(url), True)
        for p in again:  # the places of the last visit, also if the app runs at another port now
            add(dict(p, url=urllib.parse.urljoin(base, short(p['url'])), press=press or p.get('press')), p['label'], True)
        for p in pages: add(dict(url=urllib.parse.urljoin(base, p), press=press), short(urllib.parse.urljoin(base, p)), True)
        order = []

        def work():
            tabs = None
            while True:
                with gate:
                    while not queue and busy[0]: gate.wait(.2)
                    if not queue or len(order) >= most: gate.notify_all(); break
                    place = queue.pop(0)
                    order.append(place)
                    busy[0] += 1
                label = place['label']
                try:
                    if not tabs: tabs = self.tab('phone'), self.tab('desk')
                    for last in (False, True):
                        try:
                            try: desk = self.desk(tabs[1], place)
                            except NoPicture: raise
                            except Gone:
                                if not place.get('tab'): raise
                                desk = None  # this button is only there on a phone
                            if desk:
                                if desk['status'] >= 400 and len(order) > 1: raise Gone(f'it answers {desk["status"]}')
                                if desk['where'][0] != short(place['url']) and re.sub(r'/index\.html?$', '/', desk['where'][0]) in seen and not place.get('tab'): raise Gone(f'it leads to {desk["where"][0]}')
                                with gate:
                                    if not pages:
                                        for path, _ in desk['links']: add(dict(url=urllib.parse.urljoin(base, path)), path)
                                    gate.notify_all()
                            phone = self.scan(tabs[0], place, desk, last)
                            break
                        except NoPicture:
                            if last: raise
                            tabs = self.renew(tabs, label)
                    with gate:
                        if not pages:
                            for path, _ in phone['links']: add(dict(url=urllib.parse.urljoin(base, path)), path)
                            if len(order) == 1 or phone['path'] == short(url):
                                for t in phone['tabs']: add(dict(url=place['url'], tab=t), f'{label} > {t["label"]}')
                        gate.notify_all()
                    results[label] = dict(label=label, phone=phone, desk={k: v for k, v in (desk or {}).items() if k in ('map', 'shot', 'size', 'wide', 'missing')})
                    self.say(f'  {label}')
                except (Gone, OSError) as e:
                    failed[label] = str(e)
                    if isinstance(e, NoPicture): self.unseen.append(label)
                    if isinstance(e, NoPicture) or not settled(str(e)): self.missed.append(place)  # the next visit tries it again
                    try: tabs[0].js('1'); tabs[1].js('1')
                    except (Gone, OSError, TypeError): tabs = None
                finally:
                    with gate: busy[0] -= 1; gate.notify_all()

        threads = [threading.Thread(target=work, daemon=True) for n in range(max(1, workers))]
        for t in threads: t.start(); time.sleep(.02)
        for t in threads: t.join()
        return [results[p['label']] for p in order if p['label'] in results], failed, [p['label'] for p in queue + later]


def settled(why): return any(s in why for s in ('nothing changes', 'leads to', 'not there'))  # it is no page of its own, so nobody has to try it again


def sig(x): return x['key'], x.get('side'), x.get('end'), x.get('other', {}).get('key')


def short(url):
    u = urllib.parse.urlparse(url)
    return (u.path or '/') + (f'?{u.query}' if u.query else '') + (f'#{u.fragment}' if re.match('!?/', u.fragment) else '')


def local(url):
    """Is it on this computer?"""
    host = (urllib.parse.urlparse(url).hostname or '').lower()
    return host in ('localhost', '::1', '0.0.0.0') or re.fullmatch(r'127(\.\d{1,3}){3}', host) is not None or host.endswith(('.localhost', '.test'))
