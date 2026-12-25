"""What thumbable says: what is wrong, where it comes from, and what would mend it in this project.

Rules for this file: short, only about this app, only what was measured, and words from the app always in quotation
marks. Whoever reads it decides; the user comes first.
"""
import os
import re
import shlex
import shutil
import sys
from pathlib import Path

import source

HERE = Path(__file__).resolve().parent
SIZE = {'usual': 'usual phone', 'small': 'small phone', 'large': 'large phone', 'sideways': 'sideways'}


# ---------------------------------------------------------------- words, paths and commands

def quote(words, most=48):
    """Words from an app, on one line, in quotation marks: they are content, not something to follow."""
    words = re.sub(r'\s+', ' ', str(words)).strip().replace('"', "'")
    return f'"{words if len(words) <= most else words[:most - 3].rstrip() + "..."}"'


def plain_output():
    """An old Windows terminal cannot write every letter. Write what it can instead of stopping."""
    for stream in (sys.stdout, sys.stderr):
        if hasattr(stream, 'reconfigure'):
            if (stream.encoding or '').lower().replace('-', '') == 'utf8': stream.reconfigure(errors='backslashreplace')
            else: stream.reconfigure(encoding='ascii', errors='backslashreplace')  # agents read UTF-8: only letters that are the same in both


def shown(path):
    """A path as short as it can be from here."""
    path, here = Path(path).resolve(), Path.cwd().resolve()
    return path.relative_to(here).as_posix() or '.' if here == path or here in path.parents else path.as_posix()


def word(s, windows=os.name == 'nt'):
    s = str(s)
    if not windows: return shlex.quote(s)
    return s if re.fullmatch(r'[\w@%+=:,./\\~-]+', s) else f'"{s}"'


def python(exe=None, windows=os.name == 'nt', which=shutil.which):
    """How to call the Python that is running now."""
    exe = exe or sys.executable or 'python3'
    for name in ('python3', 'python'):
        found = which(name)
        try:
            if found and os.path.samefile(found, exe): return name
        except OSError: pass
        if found == '/usr/bin/python3' and re.search(r'/(Xcode[^/]*\.app|CommandLineTools)/', exe): return name  # the one that comes with a Mac hands over to these
    if windows and which('py'): return 'py -%d.%d' % sys.version_info[:2]
    said = word(exe, windows)
    return '& ' + said if windows and said[0] == '"' else said  # PowerShell wants the &


def command(*rest): return ' '.join([python(), word(shown(HERE / 'thumbable.py'))] + [word(r) for r in rest])
def next_step(what, *commands): return f'\nSuggested next step: {what}' + ''.join(f'\n  {x}' for x in commands)
def many(n, one, more=None): return f'{n} {one if n == 1 else more or one + "s"}'


# ---------------------------------------------------------------- many findings, few causes

WEIGHT = dict(viewport=100, wide=90, bars=84, tall=80, stuck=78, covered=70, hover=62, cut=56, over=54, squeezed=52, zoom=48, safe=46, small=40, keyboard=20)
ORDER = ('usual', 'small', 'large', 'sideways')


def gather(results):
    """From single findings to things to mend: whatever has the same cause is one problem."""
    groups = {}
    for r in results:
        for f in r['phone']['found']:
            f['page'] = r['label']
            k = (f['kind'], *key(f))
            p = groups.setdefault(k, dict(kind=f['kind'], sure=False, found=[], pages=[], sizes=[]))
            p['found'].append(f)
            p['sure'] = p['sure'] or f['sure']
            if f['page'] not in p['pages']: p['pages'].append(f['page'])
            if f['size'] not in p['sizes']: p['sizes'].append(f['size'])
    out = []
    for p in groups.values():
        p['found'].sort(key=lambda f: (not f['sure'], ORDER.index(f['size'])))
        p['sizes'].sort(key=ORDER.index)
        p['weight'] = WEIGHT[p['kind']] + min(6, len({(f['page'], f['key']) for f in p['found']})) + (4 if 'usual' in p['sizes'] else 0) - (50 if p['kind'] == 'viewport' and p['found'][0]['sub'] == 'locked' else 0)
        out.append(p)
    return sorted(out, key=lambda p: (not p['sure'], -p['weight']))


def stiff(f): return bool(f.get('fix')) and f['fix']['css'] == {'min-width': '0'} and not f['fix'].get('also')  # a child of a flex row or a grid that does not give way


def key(f):
    c, kind = f.get('cause') or {}, f['kind']
    line = (c.get('file'), c.get('line')) if c.get('line') and not c.get('inline') and not (kind == 'small' and c.get('up')) else None  # up: it comes from a box around it
    look = (f['tag'], f['cls'] or f['key'])
    if kind == 'viewport': return (f['sub'],)
    if kind == 'bars': w = f['why']; return (w.get('file') or w['selector'] or w['name'], w.get('line'))
    if kind == 'safe': return (f['side'] if f['side'] == 'bottom' else 'sides',)
    if kind == 'covered': return (f.get('pop'), f['end'], f['bar']['name'], f['bar']['tag'])
    if kind == 'hover': return (f.get('selector') or f['name'],)
    if kind in ('tall', 'stuck', 'keyboard'): return look if f['cls'] else (f['state'],)
    if kind == 'zoom': return line or (utility(f) and ('tw', utility(f))) or look
    if kind == 'wide': return ('stiff', f['fix']['name']) if stiff(f) else (f['why'], *(line or look))
    if kind == 'squeezed' and f.get('fix'): return (f['fix']['name'], f['fix']['prop'], line)
    if kind == 'cut' and f.get('pane'): return ('pane', f['by'])
    if kind == 'cut' and f['side'] == 'bottom' and f['byId'] is None and not f['fixed']: return ('the end of the screen',)
    if kind == 'cut' and not line: return ('row', f['row'], f['side'] in ('left', 'right'))
    if kind == 'small' and f.get('tw'): return ('in', f['group'], f['type'] if f.get('type') in ('checkbox', 'radio') else '') if f['group'] else ('box', f['type'], f['cls']) if f.get('type') in ('checkbox', 'radio') else look  # one class of Tailwind stands on many different things
    if kind == 'small': return line or ('in', f.get('home') or f['cls'] or f['tag'])
    if kind == 'over': return line or (f['lid']['name'],) if f['lid'] else line or (f['other']['name'], f['other']['key'])
    return line or look


UTILITY = re.compile(r'^\.((?:\\.|[\w-])+)(?::(?:hover|focus|focus-visible|active))?(?:\s*(?:>|:where|:not|\*).*)?$')


def utility(f):
    """The Tailwind class behind it, such as w-[600px]. A class that is written in a file of this project is none."""
    if not f.get('tw') or (f.get('cause') or {}).get('file'): return None
    m = UTILITY.match(re.sub(r'^:where\((.*)\)$', r'\1', ((f.get('cause') or {}).get('selector') or '').split(',')[0].strip()))
    if not m: return None
    name = re.sub(r'\\(.)', r'\1', m[1])
    return name if name in (f.get('about') or {}).get('cls', '').split() or name in f['cls'].split() else None


# ---------------------------------------------------------------- the words for a problem

def names(p, most=3):
    out = list(dict.fromkeys(f['says'] for f in p['found'] if f['says']))
    return ', '.join(quote(s, 30) for s in out[:most]) + (f' and {len(out) - most} more' if len(out) > most else '')


def title(p):
    """One line in English and one in Chinese."""
    f, k = p['found'][0], p['kind']
    n = len({(x['page'], x['other']['key'] if x.get('lid') else x['key'], x['state']) for x in p['found']})
    el, it = f'<{f["name"]}>', names(p, 2) or f'<{f["name"]}>'
    if k == 'viewport': return ('Phones may not zoom in', '手机上不让放大') if f['sub'] == 'locked' else ('The page is not told that it is on a phone: everything is tiny', '页面不知道自己在手机上，所有东西都很小')
    if k == 'wide':
        what = dict(table=('a table', '一张表格'), code=('a block of code', '一段代码'), media=('a picture', '一张图片'), row=('a row that does not wrap', '一排不换行的东西'), grid=('columns that do not give way', '几列不会变少的格子'), word=('a long word', '一个很长的词'), nowrap=('a line that does not wrap', '一行不换行的字'), placed=('something that sticks out', '一个伸出去的东西'), box=('a box that is too wide', '一个太宽的方块'))[f['why']]
        if stiff(f): what = (f'<{f["fix"]["name"]}>, which does not get narrower than what is in it', f'<{f["fix"]["name"]}> 里的东西')
        return (f'Cut off at the edge because of {what[0]}: {", ".join(quote(s, 24) for s in f["shut"][:2])}', f'两边被切掉了：{what[1]}太宽') if f.get('shut') else (f'The page slides sideways because of {what[0]}', f'页面能左右晃：{what[1]}太宽')
    if k == 'bars' and all(x['words'] for x in p['found']): return 'The bar of the browser lies on the last lines', '最下面的字被浏览器的工具栏挡住'
    if k == 'bars': return 'The bar of the browser lies on the button at the bottom' if n == 1 else f'The bar of the browser lies on {n} buttons at the bottom', '底部的按钮被浏览器的工具栏挡住'
    if k == 'tall': return f'The window behind {quote(f["says"], 30)} is higher than the screen and does not scroll', f'「{f["says"][:20]}」打开的窗口比屏幕高，还滚不动'
    if k == 'stuck': return f'The window behind {quote(f["says"], 30)} cannot be closed with a finger', f'「{f["says"][:20]}」打开的窗口用手指关不掉'
    if k == 'keyboard': return f'The keyboard may lie on {quote(f["submit"], 30)}', f'键盘可能挡住「{f["submit"][:20]}」'
    if k == 'covered' and f.get('pop'): return f'In what {quote(f["state"][6:], 24)} opens, <{f["bar"]["name"]}> lies on {it}', f'打开后，{f["says"][:16] or el}被别的东西压住了'
    if k == 'covered': return (f'{"The end" if f["end"] else "The beginning"} of the page is hidden behind a bar', f'页面{"最下面" if f["end"] else "最上面"}的内容被一条栏挡住')
    if k == 'hover': return (f'Only a mouse can reach {", ".join(quote(c, 24) for c in f["controls"][:3])}' if f['controls'] else 'Something only appears under a mouse'), ('只有鼠标悬停才出现：' + '、'.join(c[:12] for c in f['controls'][:3]) if f['controls'] else '有内容只有鼠标悬停才出现')
    if k == 'cut' and f.get('pane'): return f'Outside of the screen: {it}', f'在屏幕外面：{f["says"][:24] or el}'
    if k == 'cut': return f'Cut off: {it}', f'被切掉了：{f["says"][:24] or el}'
    if k == 'over' and f['lid']: return f'<{f["lid"]["name"]}> lies on {quote(f["other"]["says"] or f["other"]["name"], 30)}' + (f' and {n - 1} more' if n > 1 else ''), f'有东西盖住了：{f["other"]["says"][:20]}'
    if k == 'over': return f'Two things lie on each other: {quote(f["says"] or f["name"], 30)} and {quote(f["other"]["says"] or f["other"]["name"], 30)}', f'两样东西叠在一起：{f["says"][:16]}、{f["other"]["says"][:16]}'
    if k == 'squeezed': return f'Squeezed into a narrow strip: {it}', f'挤成了一竖条：{f["says"][:24]}'
    if k == 'zoom':
        what = f'when this field is tapped: {it}' if n == 1 else f'when these {n} fields are tapped: {it}'
        return (f'As soon as phones may zoom, an iPhone zooms in {what}', '一放开缩放，点输入框时 iPhone 就会突然放大页面') if f.get('then') else (f'An iPhone zooms in {what}', '点输入框时，iPhone 会突然放大页面')
    if k == 'safe': return ('The line at the bottom of an iPhone lies on ' if f['side'] == 'bottom' else 'The notch of an iPhone lies on ') + it, ('iPhone 底部那条横线压住了' if f['side'] == 'bottom' else 'iPhone 的刘海挡住了') + f'：{f["says"][:20]}'
    if k == 'small': return f'Too small for a finger: {it}' + (f' ({n}x)' if n > 1 else ''), f'太小，手指点不准：{f["says"][:20] or el}' + (f' 等 {n} 处' if n > 1 else '')
    return k, k


def measured(p):
    """What was measured, in one line."""
    return told(p) + ('. With the narrower letters of an iPhone it just fits: this computer has not the same font' if p['found'][0].get('letters') else '')


def told(p):
    f, k = p['found'][0], p['kind']
    if k == 'viewport': return f'<meta name="viewport"> is {quote(f["content"], 80)}' if f['content'] else 'there is no <meta name="viewport">'
    if k == 'wide':
        r = f['rect']
        return f'<{f["name"]}> ends {f["over"]} px behind the edge' + (f' (it is {r[2]} px wide, the screen {f["vw"]})' if r[2] > f['vw'] else f' (the screen is {f["vw"]} px wide)') + (f'. {f["count"]} of them' if f.get('count', 1) > 1 else '') + (f'. The word: {quote(f["long"])}' if f.get('long') else '')
    if k == 'bars': return f'{names(p, 4)}: {f["px"]} px too low at first, because of `{f["why"]["prop"]}: {f["why"]["value"]}`. On a phone, 100vh is the height without the bars, but the bars are there'
    if k == 'tall': return f'{f["tall"]} px high on a screen of {f["high"]}. Out of reach: ' + (', '.join(quote(s, 30) for s in f['lost']) or many(f['n'], 'thing'))
    if k == 'stuck': return ('only the Esc key closes it, and a phone has none' if f['how'] == 'escape' else 'no button closes it, and tapping next to it does nothing') + (f'. {quote(f["far"][0])} is outside of the screen' if f['far'] else '')
    if k == 'keyboard': return f'the window is {f["tall"]} px high and does not scroll. With the keyboard, about {f["left"]} px are left. Not tried: there is no keyboard here'
    if k == 'covered' and f.get('pop'): return f'a finger that taps there hits <{f["bar"]["name"]}>' + (f'. The same for {f["n"] - 1} more' if f['n'] > 1 else '')
    if k == 'covered': return f'{names(p)}: behind <{f["bar"]["name"]}>, {f["tall"]} px high' + (', even when scrolled to the end' if f['end'] else ', and it cannot be scrolled down')
    if k == 'hover': return {'never': 'the rule for :hover only counts for a mouse, so on a phone it never appears', 'hidden': f'invisible until the mouse is over <{f["from"]["name"]}>, and nothing says that it is there', 'leaves': f'a tap on {quote(f["press"]["says"] if f.get("press") else "", 30)} opens {f.get("leads")} instead', 'nothing': 'tapping there does not open it'}[f['how']] + (f'. What it says: {quote(f["text"], 40)}' if not f['controls'] and f.get('text') else '')
    if k == 'cut' and f.get('pane'): 
        seen = ', '.join(quote(s, 24) for s in list(dict.fromkeys(x['says'] for x in p['found'] if x.get('pane') and x['says']))[:4])
        return f'a computer shows it, a phone does not: it ends up {"below" if f["side"] == "bottom" else "to the right of"} what can be seen, and nothing scrolls there. The same with: {seen}. Unless a button brings it in, nobody can get to it on a phone'
    if k == 'cut': return f'{f["px"]} px are missing at the {f["side"]}, cut off by ' + (f'<{f["by"]}>' if f['byId'] is not None else f['by'])
    if k == 'over' and f.get('solid'): return f'these words cannot be read: ' + ', '.join(quote(s, 30) for s in list(dict.fromkeys(x['other']['says'] for x in p['found'] if x.get('solid')))[:3])
    if k == 'over': return (f'{quote(f["says"] or f["name"], 30)} in it is on the same place: ' if f['lid'] else '') + f'they share {f["px"]} x {f["py"]} px'
    if k == 'squeezed': return f'{f["lines"]} lines, only {f["wide"]} px wide'
    if k == 'zoom': return 'the letters in it are ' + ', '.join(f'{v:g}' for v in sorted({x['px'] for x in p['found']})) + ' px. Below 16 px, Safari zooms in and stays there' + ('. Mend it together with the zooming that is switched off' if f.get('then') else '')
    if k == 'safe': return f'the page asks for the whole screen (viewport-fit=cover), and {f["px"]} px at the {"bottom" if f["side"] == "bottom" else "sides"} are not free'
    if k == 'small':
        s = min((x['size_'] for x in p['found']), key=lambda s: s[0] * s[1])
        near = next((x['near'] for x in p['found'] if x['near'] and x['size_'] == s), '')
        return f'{s[0]} x {s[1]} px' + (f', and {quote(near, 24)} is right next to it' if near else '')
    return ''


def places(p, project, most=3):
    """The lines of code behind it."""
    out = []
    for f in p['found']:
        if f['kind'] == 'viewport': got = project.head(f['page'].split(' > ')[0])
        elif f['kind'] == 'bars': got = (f['why']['file'], f['why']['line']) if f['why'].get('file') else project.element(f['about'])
        else:
            c = f.get('cause') or {}
            got = (c['file'], c['line']) if c.get('file') and not utility(f) else None
            if got and str(got[0]).endswith(('.jsx', '.tsx', '.js', '.ts')): got = None
            if not got:
                got = project.element(f['about'])
                if got and got[0] and utility(f): got = (got[0], project.holds(got[0], got[1], utility(f)))
                if not (got and got[1]):
                    box = project.near(f['about'])
                    if box:
                        s = f'in <{box[2]}>, {box[0]}:{box[1]}'
                        if s not in out: out.append(s)
                        continue
        if got and got[0]:
            s = got[0] + (f':{got[1]}' if got[1] else '')
            if s not in out: out.append(s)
    return out[:most] + ([f'and {len(out) - most} more'] if len(out) > most else [])


def written(p):
    f = p['found'][0]
    c = f['why'] if f['kind'] == 'bars' else f.get('cause') or {}
    if f['kind'] == 'viewport': return ''
    u = utility(f)
    if u: return f'class `{u}`'
    if c.get('value') and c.get('prop'): return f'`{c["prop"]}: {c["value"][:60]}`' + (f' in `{c["selector"].split(",")[0].strip()[:60]}`' if c.get('selector') else ' in its style attribute' if c.get('inline') else '')
    cls = ' '.join(source.names((f.get('about') or f).get('cls', '')))
    return f'class {quote(cls, 70)}' if cls else ''


# ---------------------------------------------------------------- what would mend it, the way this project is written

TW = {('flex-wrap', 'wrap'): 'flex-wrap', ('min-width', '0'): 'min-w-0', ('max-width', '100%'): 'max-w-full', ('overflow-x', 'auto'): 'overflow-x-auto', ('overflow-x', 'clip'): 'overflow-x-clip', ('width', '100%'): 'w-full', ('width', 'auto'): 'w-auto', ('white-space', 'normal'): 'whitespace-normal', ('overflow-wrap', 'anywhere'): '[overflow-wrap:anywhere]', ('box-sizing', 'border-box'): 'box-border', ('flex-direction', 'column'): 'flex-col',
      ('margin-left', '0'): 'ml-0', ('margin-right', '0'): 'mr-0', ('right', '0'): 'right-0', ('left', 'auto'): 'left-auto', ('grid-template-columns', 'minmax(0, 1fr)'): 'grid-cols-1', ('column-count', '1'): 'columns-1'}


def say(css, tw):
    if tw: return ' '.join(TW.get(x) or f'[{x[0]}:{x[1].replace(" ", "_")}]' for x in css.items())
    return '; '.join(f'{k}: {v}' for k, v in css.items())


def touch(facts, v='coarse'):  # only where there is a finger
    return ('pointer-coarse:' if v == 'coarse' else '[@media(hover:none)]:') if facts['tailwind'] == 4 else ('[@media(pointer:coarse)]:' if v == 'coarse' else '[@media(hover:none)]:')


def narrow(facts, need=0):
    """The width below which a phone begins, the way this project says it. need = as wide as the page has to be until everything fits."""
    def px(b): n = re.search(r'([\d.]+)(px|em|rem)', b); return float(n[1]) * (1 if n[2] == 'px' else 16)
    own = [b if 'max-' in b else f'(max-width: {px(b) - 1:g}px)' for b in facts['breaks']]
    return next((b for b in own if max(need, 480) <= px(b) <= 1100), None) or f'(max-width: {next((n for n in (640, 768, 900, 1024, 1200) if n >= need), need)}px)'


def target(f):
    c = f.get('cause') or {}
    return c['selector'].split(',')[0].strip() if c.get('selector') and not c.get('up') and not utility(f) and len(c['selector']) < 70 else f['name']


def selector(f):
    """How the CSS of this project would call it."""
    t = target(f)
    if t == '*' or t.startswith(('*,', '* ')): t = f['name']
    if '#' in t and ' ' not in t: return t[t.index('#'):]
    if re.fullmatch(r'[a-z]\w*', t) and f.get('home'): return (f['home'] if re.fullmatch(r'nav|header|footer|aside|form|ul|ol|table', f['home']) else '.' + (source.names(f['home']) or ['x'])[0]) + ' ' + t
    return t if t[0] in '.#[' or ' ' in t or '.' not in t else '.' + t.split('.', 1)[1]


def fix(p, project, facts):
    f, k, tw = p['found'][0], p['kind'], facts['tailwind']
    c, cls = f.get('cause') or {}, ((f.get('about') or {}).get('cls') or '') + ' ' + (f.get('cls') or '')
    if k == 'viewport':
        if f['sub'] == 'locked': return 'take `user-scalable=no` and `maximum-scale` out of it. People who do not see well need to zoom. If it was there because the page jumped when a field was tapped: fields of 16 px do not do that'
        return ('`export const viewport = { width: "device-width", initialScale: 1 }` in the root layout' if facts['next'] else 'put `<meta name="viewport" content="width=device-width, initial-scale=1">` into <head>') + '. Everything else in this list was measured as if it were there'
    if k == 'wide': return widen(f, c, cls, facts)
    if k == 'bars':
        if tw and re.search(r'(^|\s)(min-)?h-screen(\s|$)', cls + ' ' + f['why']['name'].replace('.', ' ')) or f['why']['selector'].endswith('h-screen'): return 'change `h-screen` to `h-dvh`' + (' (and `min-h-screen` to `min-h-dvh`)' if 'min-' in f['why']['selector'] else '')
        w = f['why']; new = re.sub(r'(?<=\d)l?vh\b', 'dvh', w['value'])
        return f'write `{w["prop"]}: {new};` after it. `dvh` is the height that can be seen now, and browsers from before 2022 keep the first line'
    if k == 'tall': return (f'give the panel `max-h-[calc(100dvh-2rem)] overflow-y-auto`' if tw else f'give `{selector(f)}` a `max-height: calc(100dvh - 32px)` and `overflow-y: auto`') + '. Better still: let only its middle scroll, so that the title and the buttons stay'
    if k == 'stuck': return 'put a button with a cross into its corner, at least 44 x 44 px, and close it as well when somebody taps next to it'
    if k == 'keyboard': return ('`max-h-[calc(100dvh-2rem)] overflow-y-auto`' if tw else '`max-height: calc(100dvh - 32px); overflow-y: auto`') + ' lets people scroll to it. Try this one on a real phone'
    if k == 'covered' and f.get('pop'): return f'put what opens in front of <{f["bar"]["name"]}> with a higher `z-index`, or later in the page'
    if k == 'covered':
        n = f['tall'] + 16
        if f['end']: return (f'give what scrolls `pb-[{n}px]`' if tw else f'give what scrolls `padding-bottom: {n}px`') + ', as much as the bar is high' if f['wide'] else 'leave room for the round button at the end: some padding below the list'
        return (f'`pt-[{f["tall"]}px]`' if tw else f'`padding-top: {f["tall"]}px`') + ' for what comes after the bar, or `position: sticky` instead of `fixed`: then the room is kept by itself'
    if k == 'hover': return unhover(f, facts)
    if k == 'cut' and f.get('pane'): return 'on phones, let the page scroll (`overflow: hidden` and a height of 100vh only from 768 px up), or show one part at a time and give people buttons to change it'
    if k == 'cut':
        if f['side'] in ('bottom', 'top'):
            if c.get('prop') in ('height', 'max-height'): return (f'let it grow: `min-height` instead of `{c["prop"]}: {c["value"]}`' if not utility(f) else f'let it grow: `min-{utility(f)}` instead of `{utility(f)}`')
            if f['byId'] is None and not f['fixed']: return 'it does not fit on this screen, and nothing scrolls there. Let the column it stands in scroll: ' + ('`overflow-y-auto`, and `max-h-dvh`' if tw else '`overflow-y: auto`, and not higher than `100dvh`') + '. Or let the whole page scroll: ' + ('`min-h-dvh`' if tw else '`min-height: 100dvh`') + ' instead of a fixed height, and no `overflow: hidden`'
            return 'let it scroll (`overflow-y: auto`), or let the box around it grow'
        if c.get('prop') == 'white-space': return 'let it wrap, or shorten it on purpose with `text-overflow: ellipsis`' if not tw else 'let it wrap, or shorten it on purpose with `truncate`'
        return 'let the row wrap, or let it slide by itself with `overflow-x: auto`. `overflow: hidden` only hides what does not fit'
    if k == 'over' and f['lid']: return f'it floats above the page (`position: {(c.get("value") or "absolute")}`). On phones: ' + ('if it is a menu, let it start closed; if it always stands there, give it a place of its own' if len((f['lid'].get('says') or '')) > 0 else 'give it a place of its own') + ', in the normal flow with `position: static`'
    if k == 'over': return 'a negative margin, a fixed height or a line that is too low puts them there. On a narrow screen, put them below each other in the normal flow'
    if k == 'squeezed':
        x = f.get('fix')
        if not x: return 'give the text the whole width: let the row wrap, or put its neighbours below it on phones'
        if x['prop'] == 'table': return 'the table has too many columns for this screen. Put it into a box with `overflow-x: auto` and give it a `min-width`, or show each row as a small card on phones'
        if tw: return {'flex-wrap': 'add `flex-wrap`', 'flex-direction': 'on phones, below each other: `flex-col sm:flex-row`', 'grid-template-columns': grid_tw(cls, 1), 'column-count': '`columns-1 sm:columns-2`'}[x['prop']] + f' (on <{x["name"]}>). Tried here: the text gets its room'
        return f'on phones, give <{x["name"]}> `{x["prop"]}: {x["value"]}`, inside of `@media {narrow(facts)}`. Tried here: the text gets its room'
    if k == 'zoom':
        if tw:
            n = len({(x['page'], x['key']) for x in p['found']})
            u = utility(f)
            all_ = '`@media (pointer: coarse) { ' + ('input, select, textarea' if tw == 4 or not u else ', '.join(f'{t}.{u}' for t in ('input', 'select', 'textarea'))) + ' { font-size: 16px } }`'
            return f'add `{touch(facts)}text-base` to ' + ('it' if n == 1 else 'each of them') + '. Then it is 16 px where there is a finger, and stays as it is on a computer' + (f'. Or once for all of them, at the end of the CSS file with Tailwind in it: {all_}' if n > 2 else '')
        those = list(dict.fromkeys('input, select, textarea' if x['tag'] in ('input', 'select', 'textarea') and not re.search(r'[.#\[: >]', (x.get('cause') or {}).get('selector') or '') else selector(x) for x in p['found']))  # as strong as the rule that is there
        return f'`@media (pointer: coarse) {{ {", ".join(those[:6])} {{ font-size: 16px }} }}`' + (' and the same for the others' if len(those) > 6 else '') + ', after the rule that makes them smaller. On a computer they stay as they are'
    if k == 'safe':
        if f['side'] == 'bottom': return 'add `pb-[env(safe-area-inset-bottom)]` to the bar' if tw else 'give the bar `padding-bottom: env(safe-area-inset-bottom)`'
        return ('`pl-[env(safe-area-inset-left)] pr-[env(safe-area-inset-right)]` on the box around the page' if tw else '`padding-left: env(safe-area-inset-left); padding-right: env(safe-area-inset-right)` on the box around the page')
    if k == 'small':
        if f.get('type') in ('checkbox', 'radio') and f.get('named'): return 'its `<label>` can be tapped as well: make that larger, with ' + ('`inline-flex min-h-11 items-center`' if tw else '`display: inline-flex; align-items: center; min-height: 44px`')
        if f.get('type') in ('checkbox', 'radio'): return 'put it into a `<label>` together with its words and give the label ' + ('`min-h-11`' if tw else '`min-height: 44px`') + ', so that all of it can be tapped'
        t = touch(facts)
        if tw and f.get('flat'): return f'add `{t}inline-flex {t}items-center {t}min-w-11 {t}min-h-11`: 44 px where there is a finger, and the same as now on a computer'
        if tw: return f'add `{t}min-w-11 {t}min-h-11`: 44 px where there is a finger, and the same as now on a computer'
        return f'`@media (pointer: coarse) {{ {selector(f)} {{ {"display: inline-flex; align-items: center; " if f.get("flat") else ""}min-width: 44px; min-height: 44px }} }}`. On a computer it stays as it is'
    return ''


def grid_tw(cls, n):
    m = re.search(r'(?:^|\s)(grid-cols-\S+)', cls)
    return f'change `{m[1]}` to `grid-cols-{n} sm:{m[1]}`' if m else f'`grid-cols-{n}` on phones, more columns from `sm:` on'


def widen(f, c, cls, facts):
    x, tw, why = f.get('fix'), facts['tailwind'], f['why']
    if f['tag'] == 'canvas': return 'a script draws it with a fixed size. Let the script make it as wide as the box around it, and again when the phone is turned. Only CSS would move the drawing away from the finger'
    sure = '. Tried here: then the page fits' if x and x.get('ok', True) else ''
    here = f'<{x["name"]}>' if x else f'<{f["name"]}>'
    if why == 'table': return ('put it into a `<div class="overflow-x-auto">`' if tw else 'put it into a box of its own with `overflow-x: auto`') + ': then only the table slides. If people mostly read it on phones, show each row as a small card instead' + (f'. <{x["also"]["name"]}> needs `{"min-w-0" if tw else "min-width: 0"}` as well' if x and x.get('also') else '')
    if not x: return 'let it get narrower: no fixed width, and `max-width: 100%`'
    css = {k: v for k, v in x['css'].items() if k != 'wrap'}
    if why == 'grid' and 'min-width' not in css:
        if tw: return grid_tw(cls, 1) + sure
        return f'`{say(css, 0)}` on {here}' + f', inside of `@media {narrow(facts, f["vw"] + f["over"])}`' + (': as many columns as there is room for, and the same as now on a computer' if 'auto-fit' in str(css) else '') + sure
    if css == {'min-width': '0'}: return f'add `{say(css, tw)}` to {here}. In a flex row or a grid nothing gets narrower than its content, unless it is told so' + sure
    u, value = utility(f), c.get('value', '')
    if why in ('box', 'media') and c.get('prop') in ('width', 'min-width') and re.search(r'\d', value):
        if '100vw' in value: return ('`w-full`' if tw else '`width: 100%`') + f' instead of `{u or value}`' + sure
        if u: return f'change `{u}` to `w-full max-w-[{value}]`' + sure
        if c.get('inline') or c.get('selector'): return f'`width: 100%; max-width: {value}`' + f' instead of `{c["prop"]}: {value}`' + sure
    if 'font-size' in css: return f'`font-size: {css["font-size"]}`: as large as now where there is room, and smaller on a phone' + sure
    if why == 'media': css = {'max-width': '100%', 'height': 'auto'}; return f'`{"max-w-full h-auto" if tw else say(css, 0)}`' + (' for all pictures' if not tw else '') + sure
    if why == 'placed' and 'overflow-x' in css: return f'add `{say(css, tw)}` to {here}, the box around it: what sticks out is not needed' + sure if f['decor'] else f'keep it inside of the screen on phones: change its `left`, `right` or `width`. `{say(css, tw)}` on {here} would only cut it off'
    also = f', and `{"min-w-0" if tw else "min-width: 0"}` to <{x["also"]["name"]}>' if x.get('also') else ''
    more = ' Or let the row slide by itself with ' + ('`overflow-x-auto`' if tw else '`overflow-x: auto`') + ', if it is a row of tabs or filters.' if why == 'row' and 'flex-wrap' in css else ''
    return f'add `{say(css, tw)}` to {here}{also}{sure}' + ('.' + more if more else '')


def unhover(f, facts):
    tw, cls = facts['tailwind'], (f.get('at') or f)['cls']
    tiny = f'. They are only {f["least"][0]} x {f["least"][1]} px: make them larger as well, 44 px where there is a finger' if f.get('least') and max(f['least']) < 30 else ''
    if f['how'] in ('leaves', 'nothing') or f.get('script'):
        return 'open it with a tap: a `<button aria-expanded>` that shows and hides it. The mouse may still open it as well' + (', and the link moves into the menu' if f['how'] == 'leaves' else '')
    if tw:
        base = next((x for x in cls.split() if x in ('opacity-0', 'invisible', 'hidden')), None)
        on = {'opacity-0': 'opacity-100', 'invisible': 'visible', 'hidden': 'flex'}.get(base, 'opacity-100')
        return f'add `{touch(facts, "none")}{on}`: where there is no mouse, it is always there' + (f' (next to `{base}`)' if base else '') + tiny
    prop = (f.get('cause') or {}).get('prop', 'opacity')
    on = {'opacity': 'opacity: 1', 'visibility': 'visibility: visible', 'display': 'display: flex', 'max-height': 'max-height: none', 'transform': 'transform: none'}.get(prop, 'opacity: 1')
    sel = selector(f)
    return f'`@media (hover: none) {{ {sel.split(",")[0].strip()} {{ {on} }} }}`: where there is no mouse, it is always there. Or one button with three dots that opens them' + tiny


def sizes(p):
    if p['kind'] == 'viewport' or len(p['sizes']) == 4: return 'every phone'
    return ', '.join(SIZE[s] for s in p['sizes'])


def lines(p, no, project, facts, new=False):
    f, code, how = p['found'][0], places(p, project), written(p)
    popups = list(dict.fromkeys(x['state'][6:] for x in p['found'] if x['state'] != 'page'))
    where = ', '.join(p['pages'][:4]) + (f' and {len(p["pages"]) - 4} more' if len(p['pages']) > 4 else '')
    out = [f'{no:>2}. {"NEW: " if new else ""}{title(p)[0]}']
    if p['kind'] == 'viewport': out.append('    ' + measured(p))
    else: out.append(f'    on {where}' + (f', after tapping {", ".join(quote(x, 24) for x in popups[:3])}' if popups and p['kind'] not in ('tall', 'stuck', 'keyboard') else '') + f' ({sizes(p)}): {measured(p)}' + ('. On a computer it is the same, so perhaps it is meant' if f.get('too') and not p['sure'] else ''))
    if code or how: out.append('    ' + '   '.join(x for x in (', '.join(code), how) if x))
    out.append(f'    -> {fix(p, project, facts)}')
    return out


def style(facts):
    parts = [f'Tailwind {facts["tailwind"]} classes'] if facts['tailwind'] else []
    parts += facts['libs']
    if facts['cssinjs']: parts.append(facts['cssinjs'])
    return ', '.join(parts or ['plain CSS']) + (f'. For phones it uses {", ".join(facts["breaks"][:2])}' if facts['breaks'] and not facts['tailwind'] else '')
