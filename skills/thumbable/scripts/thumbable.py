"""Find what is broken on phones in a web app, and check again after it was mended.

    python3 thumbable.py look http://localhost:5173       # the app is running
    python3 thumbable.py look .                           # a folder with plain HTML files: they are served from here
    python3 thumbable.py look http://localhost:5173       # again, after the changes: what is fixed, what is left, what is new

It opens every page it can reach in the Chrome, Chromium or Edge of this computer, in a window that nobody sees, on four
screens of phones and on one of a computer, with a finger instead of a mouse, and measures what does not work. On Windows
write python instead of python3.
It ends with 0 (nothing left), 1 (something to fix), 2 (wrong use) or 3 (no browser: nobody has seen the pages).
"""
import argparse
import base64
import functools
import http.server
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

import hints
import report
import source
import visit
from visit import MENUS
from browser import Browser, Gone, NoPicture, NotSeen, Tab

VERSION = '0.1.1'
PORTS = (5173, 3000, 8080, 4321, 8000, 4200, 5000, 3001, 5174, 1234, 8888, 4173, 1313, 9000)


def answers(url, wait=4):
    """What the address says, or None if nobody is there. Never through a proxy."""
    try:
        with urllib.request.build_opener(urllib.request.ProxyHandler({})).open(urllib.request.Request(url, headers={'Accept': 'text/html'}), timeout=wait) as r: return r.read(200_000).decode('utf-8', 'replace')
    except urllib.error.HTTPError as e: return e.read(2000).decode('utf-8', 'replace') or ' '
    except (OSError, ValueError): return None


class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *_): pass
    def end_headers(self): self.send_header('Cache-Control', 'no-store'); super().end_headers()


def serve(folder):
    """Plain files, only for this computer, only while this runs."""
    s = http.server.ThreadingHTTPServer(('127.0.0.1', 0), functools.partial(Quiet, directory=str(folder)))
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return f'http://127.0.0.1:{s.server_port}/'


def how_to_start(project):
    scripts = project.package.get('scripts') or {}
    name = next((n for n in ('dev', 'start', 'serve', 'develop', 'preview') if n in scripts), None)
    tool = 'pnpm' if (project.root / 'pnpm-lock.yaml').exists() else 'yarn' if (project.root / 'yarn.lock').exists() else 'bun' if (project.root / 'bun.lockb').exists() or (project.root / 'bun.lock').exists() else 'npm'
    if name: return f'{tool} run {name}'
    if (project.root / 'manage.py').exists(): return 'python manage.py runserver'
    if (project.root / 'Gemfile').exists(): return 'bin/rails server'
    return ''


def running():
    out = []
    for p in PORTS:
        text = answers(f'http://localhost:{p}/', .4)
        if text and '<' in text: out.append((p, (re.search(r'<title[^>]*>([^<]*)', text) or ['', ''])[1].strip()))
        if len(out) > 2: break
    return out


def stranger(project, url, files):
    """Who is behind this address, when it is not the app in this folder: two apps want the same port, and the other one was first. '' if it is ours, or if nobody can tell."""
    port = urllib.parse.urlparse(url).port or 80
    homes = []
    if shutil.which('lsof'):  # the folder in which the server was started
        def ask(*words):
            try: return subprocess.run(['lsof', '-nP', *words], capture_output=True, text=True, timeout=8).stdout.split('\n')
            except (OSError, subprocess.SubprocessError): return []
        for pid in {x[1:] for x in ask(f'-iTCP:{port}', '-sTCP:LISTEN', '-Fp') if x[:1] == 'p'}: homes += [Path(x[1:]).resolve() for x in ask('-a', '-p', pid, '-d', 'cwd', '-Fn') if x[:1] == 'n']
    if any(h == project.root or h in project.root.parents and h != Path.home() and len(h.parts) > 1 or project.root in h.parents for h in homes): return ''
    apps = [h for h in homes if any((h / n).exists() for n in ('package.json', 'manage.py', 'Gemfile', 'composer.json', 'mix.exs', 'go.mod', 'Cargo.toml', 'pyproject.toml'))]
    if homes and len(apps) == len(homes): return f'it runs in {hints.shown(apps[0])}'
    own = [f for f in files if re.search(r'\.(jsx|tsx?|m?js|vue|svelte|astro)$', f) and not re.search(r'/node_modules/|/@|/_|/\.|/(assets|static|dist|build|vendor|lib)/', f)]  # a dev server gives the files as they are written
    away = [f for f in own if f.startswith('/src/') and not project.named(f) and not (project.root / f[1:]).exists()]
    return f'it shows {", ".join(away[:3])}, and there is no such file here' if len(away) > 1 and len(away) * 2 > len(own) else ''


def stop(*words, code=2):
    print('\n'.join(words))
    return code


# ---------------------------------------------------------------- two visits, compared

def same(a, b):
    if (a['page'], a['kind'], a['size'], a['state']) != (b['page'], b['kind'], b['size'], b['state']): return False
    if a['kind'] == 'viewport': return a['sub'] == b['sub']
    if a['kind'] == 'hover' and a.get('selector'): return a['selector'] == b.get('selector')
    return a['tag'] == b['tag'] and (a['key'] == b['key'] or bool(a['says'] or a['cls']) and (a['says'], a['cls']) == (b['says'], b['cls']))


def compare(before, now):
    pages = {r['label']: r for r in now['results']}
    out = dict(fixed=[], left=[], new=[], unseen=[])
    fresh = [f for p in now['problems'] if p['sure'] for f in p['found']]
    for p in before['problems']:
        if not p['sure']: continue
        states = []
        for f in p['found']:
            if not f['sure']: continue
            page = pages.get(f['page'])
            if not page or f['state'] != 'page' and f['state'][6:] not in page['phone']['popups']: states.append('unseen'); continue
            if any(same(f, g) for g in fresh): states.append('left'); continue
            t = find(page, f)
            if t: f['rect2'] = t[4:8]
            states.append('fixed' if t or f['state'] != 'page' or f['kind'] in ('viewport', 'hover') else 'gone')
        p['gone'] = bool(states) and all(s == 'gone' for s in states)
        if 'left' not in states: out['unseen' if 'unseen' in states and 'fixed' not in states else 'fixed'].append(p)
    old = [f for p in before['problems'] for f in p['found']]
    out['new'] = [p for p in now['problems'] if p['sure'] and not any(same(f, g) for f in p['found'] for g in old)]
    out['left'] = [p for p in now['problems'] if p['sure'] and p not in out['new']]
    first = {r['label']: r['desk'].get('missing', []) for r in before['results']}
    out['apart'] = {r['label']: less for r in now['results'] if r['label'] in first for less in [[u for u in r['desk'].get('missing', []) if u not in first[r['label']]]] if less}  # it had this the first time, and now it did not come: that is no change by the repair
    out['desk'] = [d for d in moved(before, now) if d['page'] not in out['apart']]
    return out


def join(before, now, store):
    """What the first visit did not see: whole pages, or their menus. From now on it belongs to it, so every later visit looks at it again, and nothing in it counts as broken by the repair."""
    known, extra = {r['label']: r for r in before['results']}, []

    def keep(name):
        new = f'before-{sum(1 for _ in store.glob("before-*"))}-{name}'
        shutil.copyfile(store / name, store / new)  # the next visit throws the pictures of this one away
        return new
    for r in json.loads(json.dumps(now['results'])):
        old, phone = known.get(r['label']), r['phone']
        if old and (MENUS not in old['phone']['blind'] or MENUS in phone['blind']): continue
        shots = {k: pic for k, pic in phone['shots'].items() if not old or not k.endswith('|page')}
        for pic in shots.values(): pic.update({k: keep(pic[k]) for k in ('page', 'bars') if pic.get(k)})
        extra.append(r)
        if old:
            old['phone']['found'] += [f for f in phone['found'] if f['state'] != 'page']
            old['phone'].update(popups=phone['popups'], shots={**old['phone']['shots'], **shots}, blind=[b for b in old['phone']['blind'] if b != MENUS])
            continue
        if r['desk'].get('shot'): r['desk']['shot'] = keep(r['desk']['shot'])
        before['results'].append(r)
    if extra: before['problems'] = hints.gather(before['results'])
    seen = {r['label'] for r in before['results']}
    before['failed'] = sorted({*before['failed'], *now['failed']} - seen)
    before['missed'] = [p for k, p in {p['label']: p for p in before['missed'] + now['missed']}.items() if k not in seen and k not in before['failed']]  # nobody has seen these yet


def find(page, f):
    """The same element in the new visit, to show where it is now."""
    rows = page['phone']['maps'].get(f['size']) or page['phone']['maps'].get('usual') or []
    return next((t for t in rows if t[0] == f['key'] and t[1] == f['tag']), None) or next((t for t in rows if t[1] == f['tag'] and f['says'] and t[3] and f['says'].startswith(t[3][:30])), None) or next((t for t in rows if t[2] == f['name'] and '.' in f['name']), None)


def one_apart(a, b):
    """The same place in the page, only in the box next to it."""
    a, b = a.split('/'), b.split('/')
    return len(a) == len(b) and sum(x != y for x, y in zip(a, b)) == 1


def moved(before, now):
    """Is the page on a computer still what it was? Only what has another size or place because of itself."""
    out, pages = [], {r['label']: r for r in now['results']}
    for r in before['results']:
        new = pages.get(r['label'])
        if not new or not r['desk'].get('map') or not new['desk'].get('map'): continue
        rows, some = new['desk']['map'], []
        old, now_ = {t[0] for t in r['desk']['map']}, {t[0] for t in rows}
        other = [k for k in old - now_ if any(one_apart(k, n) for n in now_ - old)]  # another slide of a carousel, another tip of the day
        by, by2 = {(t[0], t[1], t[3]): t for t in rows}, {}
        for t in rows: by2.setdefault((t[2], t[3]), t)
        for t in r['desk']['map']:
            if len(t) > 9 and t[9]: continue  # it moves by itself, so it is somewhere else every time
            n = by.get((t[0], t[1], t[3])) or (by2.get((t[2], t[3])) if t[3] else None)
            if not n or n[0] != t[0] and one_apart(t[0], n[0]): continue
            what = f'letters {t[8]:g} -> {n[8]:g} px' if abs(t[8] - n[8]) > .3 and t[3] else f'width {t[6]} -> {n[6]}' if abs(t[6] - n[6]) > 3 else f'height {t[7]} -> {n[7]}' if abs(t[7] - n[7]) > 3 and not any(k.startswith(t[0] + '/') for k in other) else f'moved sideways by {n[4] - t[4]}' if abs(t[4] - n[4]) > 3 else ''
            if what: some.append(dict(page=r['label'], name=t[2], says=t[3], what=what, key=t[0]))
        inner = [d for d in some if not any(o is not d and o['key'].startswith(d['key'] + '/') for o in some)]  # a box is only larger because something in it is
        out += inner
        if new['desk'].get('wide') and not r['desk'].get('wide'): out.insert(0, dict(page=r['label'], name='body', says='', what='the page slides sideways on a computer now', key=''))
    seen = set()
    return [d for d in out if not ((d['name'], d['what']) in seen or seen.add((d['name'], d['what'])))]


# ---------------------------------------------------------------- the visit

def look(a):
    began, project = time.time(), source.Project(a.project)
    folder = project.root / 'thumbable'
    target = a.target or '.'
    facts, served = project.facts(), False
    # ---- what to open
    if not re.match(r'https?://', target) and re.match(r'(localhost|127\.|\[::1\])', target): target = 'http://' + target
    if re.match(r'https?://', target):
        url = target
        if not visit.local(url) and not a.not_local: return stop(f'{url} is not on this computer. thumbable opens local addresses, so that nothing real is touched.', 'Start the app here and give its local address. If the user asked for this address, add --not-local.')
        if answers(url, 20) is None:
            start, others = how_to_start(project), running()
            return stop(f'Nothing answers at {url}.', *([f'Start the app first, in the background: {start}'] if start else ['Start the app first.']), *[f'Something is running at http://localhost:{p}' + (f' ({hints.quote(t)})' if t else '') + '. Is it this app?' for p, t in others])
    else:
        path = Path(target).expanduser()
        if not path.exists(): return stop(f'There is no {target} (looked from {Path.cwd().as_posix()}).', f'Give the address of the running app, such as http://localhost:5173, or a folder with an index.html.')
        where = path if path.is_dir() else path.parent
        if path.is_dir() and not (path / 'index.html').exists() or (path / 'package.json').exists() and how_to_start(project) and re.search(r'type="module"[^>]*src="/?src/|src="/src/', (path / 'index.html').read_text(encoding='utf-8', errors='replace') if (path / 'index.html').exists() else 'src="/src/'):
            start, others = how_to_start(project), running()
            html = [n for n in project.text if n.endswith('.html')][:3]
            return stop('Start the app and give its address: ' + (f'{start}   (in the background), then ' if start else '') + hints.command('look', 'http://localhost:PORT'), *[f'Something is running at http://localhost:{p}' + (f' ({hints.quote(t)})' if t else '') + '. Is it this app?' for p, t in others], *([f'Or give a folder with plain HTML. There is {", ".join(html)}'] if html and not start else []))
        try: project.site = where.resolve().relative_to(project.root).as_posix().strip('.')
        except ValueError: pass
        served = True
        url = serve(where) + (urllib.parse.quote(path.name) if path.is_file() and path.name != 'index.html' else '')
    # ---- the last visit
    store = folder / 'data'
    before = None
    if not a.fresh:
        try: before = json.loads((store / 'before.json').read_text(encoding='utf-8'))
        except (OSError, ValueError): pass
        if before and before.get('version') != VERSION: before = None
    stage = 'after' if before else 'before'
    leave = {tuple(x) for x in (before or {}).get('leave', [])}
    if a.leave:
        try: last = json.loads((store / 'now.json').read_text(encoding='utf-8')) if (store / 'now.json').exists() else before
        except ValueError: last = before
        for n in re.findall(r'\d+', a.leave):
            if last and 0 < int(n) <= len(last['problems']): leave |= {(f['kind'], f['tag'], f['cls'], f['says']) for f in last['problems'][int(n) - 1]['found']}
    folder.mkdir(exist_ok=True); store.mkdir(exist_ok=True)
    if not (folder / '.gitignore').exists(): (folder / '.gitignore').write_text('*\n')
    for old in store.glob(stage + '-*.webp'): old.unlink()
    if not before:
        for old in store.glob('after-*.webp'): old.unlink()
        for old in (store / 'now.json', folder / 'before-after.html'):
            if old.exists(): old.unlink()
    count, lock = [0], threading.Lock()

    def keep(data, what):
        with lock: count[0] += 1; name = f'{stage}-{count[0]:03d}-{what}.webp'
        (store / name).write_bytes(base64.b64decode(data))
        return name
    try: browser = Browser()
    except NotSeen as e: return only_code(project, str(e), facts)
    with browser:
        v = visit.Look(browser, project, session=saved_session(project), keep=keep)
        first = v.tab('phone')
        try:
            first.open(url)
            words = first.js('document.body?document.body.innerText.trim().length+document.querySelectorAll("input,img,canvas,svg").length:0')
            password = first.js('!!document.querySelector("input[type=password]")')
            said = first.errors[:2]
            files = [] if served else first.js('performance.getEntriesByType("resource").map(r=>r.name).filter(n=>n.startsWith(location.origin+"/")).map(n=>new URL(n).pathname)') or []
        except Gone as e: return stop(f'The page could not be opened: {e}', 'Open it once yourself, or look at what the app prints. Then run this again.')
        finally:
            try: first.close()
            except Gone: pass
        other = '' if served or a.not_local else stranger(project, url, files)
        if other:
            start = how_to_start(project)
            return stop(f'{url} is another app: {other}. This folder is {hints.shown(project.root)}. Nothing was looked at.', f'Start the app of this folder in the background{": " + start if start else ""}. If its port is taken, it takes another one: use the address that it prints.', 'If this is the right app after all, say where its code is: --project FOLDER')
        if not words: return stop(f'{url} opens, but there is nothing on the page.', *([f'The page says: {hints.quote(s, 200)}' for s in said] or ['Is this the right address? Does the app need something else that is running, such as its API?']))
        again = [r['phone']['place'] for r in before['results']] + before['missed'] if before and not a.pages else []
        if before: v.absent = {r['label']: r['desk']['missing'] for r in before['results'] if r['desk'].get('missing')}
        if before: v.wanted = {(r['label'], *k.split('|', 1)) for r in before['results'] for k in r['phone']['shots']}
        results, failed, rest = v.tour(url, max(a.most or 12, len(again)), [p for p in (a.pages or '').split(',') if p], a.workers, a.press, again, before['failed'] if again else [], bool(a.most) and a.most > len(again))
        if not results and v.unseen: return only_code(project, 'the pages open, but the browser gives no picture of them', facts)
        if not results: return stop('No page could be looked at.', *[f'  {k}: {w}' for k, w in failed.items()])
        for r in results + (before['results'] if before else []): r['phone']['found'] = [f for f in r['phone']['found'] if (f['kind'], f['tag'], f['cls'], f['says']) not in leave]
        if before and leave: before['problems'] = hints.gather(before['results'])  # else it would count as mended
        problems = hints.gather(results)
        state = dict(version=VERSION, url=url, when=time.strftime('%Y-%m-%d %H:%M'), problems=problems, results=results, failed=[k for k, w in failed.items() if visit.settled(w)], missed=v.missed, leave=[list(x) for x in leave])
        if before: join(before, state, store)
        diff = compare(before, state) if before else None
        sheet = folder / 'phones.png'
        t = None
        try: t = Tab(browser, None, (1540, 400)); seen = report.sheet(t, store, state, sheet)
        except (Gone, OSError): seen = 0
        made = report.page(store, before, state, diff, folder / 'before-after.html') if diff else False
        if diff:
            before['leave'] = state['leave']
            (store / 'now.json').write_text(json.dumps(state), encoding='utf-8')
        (store / 'before.json').write_text(json.dumps(before or state), encoding='utf-8')
    return tell(a, project, facts, state, diff, dict(sheet=sheet if seen else None, page=folder / 'before-after.html' if made else None, failed={k: w for k, w in failed.items() if k not in v.unseen}, blind=v.unseen + [f'{r["label"]} ({"; ".join(r["phone"]["blind"])})' for r in results if r['phone']['blind']], rest=rest + [p['label'] for p in (before or state)['missed'] if p['label'] not in failed], tried=len(results) + len(failed), blocked=v.blocked, seconds=time.time() - began, before=before, url=url, left=len(leave), password=password))


def tell(a, project, facts, state, diff, x):
    problems, results, many = state['problems'], state['results'], hints.many
    sure, maybe = [p for p in problems if p['sure']], [p for p in problems if not p['sure']]
    done = 1 if sure else 3 if x['blind'] else 0
    small = {}
    for r in results:
        for t in r['phone']['small'].values(): small.setdefault((t['says'], *t['size']), t)
    if a.json:
        slim = lambda p: dict(kind=p['kind'], title=hints.title(p)[0], sure=p['sure'], pages=p['pages'], phones=p['sizes'], measured=hints.measured(p), where=hints.places(p, project), now=hints.written(p), fix=hints.fix(p, project, facts), found=[{k: f.get(k) for k in ('name', 'says', 'rect', 'page', 'size', 'state')} for f in p['found'][:20]])
        print(json.dumps(dict(url=state['url'], pages=[r['label'] for r in results], not_seen=x['blind'], problems=[slim(p) for p in sure], unsure=[slim(p) for p in maybe], fixed=[hints.title(p)[0] for p in diff['fixed']] if diff else None, computer_changed=[{k: d[k] for k in ('page', 'name', 'says', 'what')} for d in diff['desk']] if diff else None, picture=x['sheet'] and hints.shown(x['sheet']), before_after=x['page'] and hints.shown(x['page'])), indent=1))
        return done
    names = [r['label'] for r in results]
    print(f'Opened {many(len(names), "page")} on four sizes of phones and on a computer, in {x["seconds"]:.0f} s: {", ".join(names[:12])}')
    opened = list(dict.fromkeys(o for r in results for o in r['phone']['popups']))
    if opened: print(f'Also tapped {", ".join(hints.quote(o, 30) for o in opened[:8])}' + (f' and {len(opened) - 8} more' if len(opened) > 8 else '') + ', and looked at what opened.')
    print(f'The layout here is written in: {hints.style(facts)}.')
    if diff:
        print(f'\nCompared with {x["before"]["when"]}: {len(diff["fixed"])} fixed, {len(diff["left"])} left, {len(diff["new"])} new.')
        if diff['unseen']: print(f'{many(len(diff["unseen"]), "problem")} could not be checked, because it was not seen this time: {", ".join(hints.title(p)[0] for p in diff["unseen"][:3])}.')
        gone = [p for p in diff['fixed'] if p.get('gone')]
        if gone: print(f'{len(gone)} of them only because the element is no longer there: {", ".join(hints.quote(p["found"][0]["says"] or p["found"][0]["name"], 30) for p in gone[:4])}. Is that meant so?')
        if diff['desk']:
            print(f'On a COMPUTER {many(len(diff["desk"]), "thing")} changed as well. Put it back, unless it was meant:')
            for t in diff['desk'][:6]: print(f'  <{t["name"]}>{" " + hints.quote(t["says"], 30) if t["says"] else ""} on {t["page"]}: {t["what"]}')
            if len(diff['desk']) > 6: print(f'  and {len(diff["desk"]) - 6} more')
            print('  Keep it for phones: put the change inside of `@media (pointer: coarse)` or `@media (max-width: 640px)`.')
        if diff['apart']:
            print(f'On a computer {", ".join(list(diff["apart"])[:4])} could not be compared, because this did not come from the net this time: {next(iter(diff["apart"].values()))[0][:90]}. Look again later.')
        elif not diff['desk']: print('On a computer it looks the same as before.')
    most = 99 if a.all else 25
    if sure:
        print(f'\n{many(len(sure), "thing")} to fix' + (', the worst first' if len(sure) > 1 else '') + ':')
        for n, p in enumerate(sure[:most], 1): print('\n'.join(hints.lines(p, n, project, facts, new=bool(diff) and p in diff['new'])))
        if len(sure) > most: print(f'    and {len(sure) - most} more. See all of them with --all')
    if maybe:
        print(f'\nNot sure, look at {"it" if len(maybe) == 1 else "them"} yourself:')
        for n, p in enumerate(maybe[:99 if a.all else 8], len(sure) + 1): print('\n'.join(hints.lines(p, n, project, facts)))
        if len(maybe) > 8 and not a.all: print(f'    and {len(maybe) - 8} more with --all')
    if small:
        some = sorted(small.values(), key=lambda t: t['size'][0] * t['size'][1])
        print(f'\nNothing to do: {many(len(some), "thing")} to tap {"is" if len(some) == 1 else "are"} below the 44 px that Apple asks for, but a finger can hit {"it" if len(some) == 1 else "them"}: ' + ', '.join(f'{hints.quote(t["says"], 24)} ({t["size"][0]} x {t["size"][1]})' for t in some[:3]) + (f' and {len(some) - 3} more' if len(some) > 3 else '') + '.')
    other = sum(r['phone']['facts'].get('letters', 100) for r in results) / len(results) - 100
    if abs(other) >= 3: print(f'This computer does not have all the fonts of an iPhone: its letters are about {abs(other):.0f}% {"wider" if other > 0 else "narrower"}. What only just fits here may not fit there, or the other way round.')
    if x['left']: print(f'Left alone, because you said so: {x["left"]}.')
    real = {k: w for k, w in x['failed'].items() if not visit.settled(w)}
    if real: print('Not opened: ' + '; '.join(f'{k} ({w[:80]})' for k, w in list(real.items())[:5]))
    if x['blind']: print(f'NOT SEEN: {"; ".join(x["blind"][:8])}. The browser gave no picture of it, so nothing is said about it. Look again when the computer is less busy, or open it yourself.')
    links = [p for p in x['rest'] if ' > ' not in p]  # the others are buttons, and have no address
    if x['rest']: print(f'Not looked at yet: {", ".join(x["rest"][:8])}' + (f' and {len(x["rest"]) - 8} more' if len(x['rest']) > 8 else '') + f'. To look at them as well: --most {-(-(x["tried"] + len(x["rest"])) // 10) * 10}' + (f'. Only at some: --pages {",".join(links[:3])}' if links else ''))
    if x['blocked']: print(f'{many(len(x["blocked"]), "request")} that could have changed data {"was" if len(x["blocked"]) == 1 else "were"} stopped while things were tapped.')
    if x['password']: print(f'\nThis is a sign-in page. To see what is behind it, let the user sign in once in a window of their own, and never ask for the password:\n  {hints.command("signin", state["url"])}')
    if a.quiet: return done
    again = hints.command('look', a.target or '.', *(['--project', a.project] if a.project != '.' else []))
    sheet = x['sheet'] and hints.shown(x['sheet'])
    if x['blind'] and not sure: print(hints.next_step('look again. Not everything was seen, so do not tell the user that it is done', again))
    elif sure: print(hints.next_step((f'open {sheet} (the numbers are the ones above), then ' if sheet else '') + 'mend the causes, first the ones that many pages share, and look again. It compares with this visit', again))
    else:
        print(hints.next_step((f'open {sheet} and look at every phone yourself. ' if sheet else '') + ('Then tell the user what was fixed, and give them ' + hints.shown(x['page']) + ' to open with a double click: two phones, before and after' if x['page'] else 'Nothing was measured that does not work. Tell the user so')))
        if real: print('  Some pages did not open, so nobody knows how they look: say which.')
        print('  This was Chrome acting as a phone. The keyboard, and how it feels, only a real phone shows: say so.')
    if sheet: print('If you cannot see pictures, go by the list, and tell the user that nobody has looked at the result.')
    return done


def only_code(project, why, facts):
    """There is no browser. Say so, and read the code instead."""
    rows = project.guess()
    print(f'NOT SEEN: {why}.\nNobody has opened the pages. This is only what the code looks like, line by line, so some of it will be fine and much is missing:')
    for f, n, what in rows[:40]: print(f'  {f}:{n}   {what}')
    if len(rows) > 40: print(f'  and {len(rows) - 40} more')
    if not rows: print('  nothing that often goes wrong on phones was found')
    print('\nTell the user that nobody has looked at the pages.')
    return 3


# ---------------------------------------------------------------- behind a sign-in

def session_file(project):
    import hashlib
    return Path(tempfile.gettempdir()) / f'thumbable-session-{hashlib.sha1(str(project.root).encode()).hexdigest()[:10]}.json'


def saved_session(project):
    try: return json.loads(session_file(project).read_text(encoding='utf-8'))
    except (OSError, ValueError): return None


def signin(a):
    """The user signs in by hand, in a window of their own. Only the session is kept, never the password."""
    if not visit.local(a.target) and not a.not_local: return stop(f'{a.target} is not on this computer.')
    project = source.Project(a.project)
    try: b = Browser(visible=not os.environ.get('THUMBABLE_TEST'), url='about:blank')
    except NotSeen as e: return stop(f'NOT SEEN: {e}', code=3)
    with b:
        from browser import Tab
        t = Tab(b)
        t.ask('Emulation.clearDeviceMetricsOverride')
        t.open(a.target)
        print('A window is open. Sign in there. This goes on by itself as soon as the sign-in page is gone.', flush=True)
        until = time.time() + 600
        while time.time() < until:
            try:
                t.listen(1)
                if t.js('document.readyState==="complete"&&!document.querySelector("input[type=password]")&&document.body.innerText.trim().length>20'):
                    t.settle()
                    if t.js('!document.querySelector("input[type=password]")'): break
            except Gone:
                return stop('The window was closed before anybody signed in.', code=1)
        else: return stop('Nobody signed in within ten minutes.', code=1)
        keep = dict(cookies=[{k: v for k, v in x.items() if k in ('name', 'value', 'domain', 'path', 'secure', 'httpOnly', 'sameSite', 'expires')} for x in t.ask('Network.getCookies')['cookies']],
                    storage={t.js('location.origin'): t.js('({local:Object.entries(localStorage),session:Object.entries(sessionStorage)})')})
    path = session_file(project)
    path.touch(mode=0o600)
    os.chmod(path, 0o600)
    path.write_text(json.dumps(keep), encoding='utf-8')
    print(f'Signed in. The session (not the password) is kept in the temporary folder until you say: {hints.command("forget")}' + hints.next_step('look again', hints.command('look', a.target)))
    return 0


def forget(a):
    project = source.Project(a.project)
    path = session_file(project)
    if path.exists(): path.unlink(); print('The session is deleted.')
    else: print('There is no session to delete.')
    return 0


def main(argv=None):
    ap = argparse.ArgumentParser(prog='thumbable.py', description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument('--version', action='version', version=VERSION)
    sub = ap.add_subparsers(dest='do', metavar='look | signin | forget')
    p = sub.add_parser('look', help='find what is wrong, or check again')
    p.add_argument('target', nargs='?', help='the local address of the running app, or a folder or a file with plain HTML')
    p.add_argument('--project', default='.', help='the folder of the code (default: here)')
    p.add_argument('--pages', help='only these pages: /,/settings,/orders/3')
    p.add_argument('--most', type=int, help='how many pages at most (default 12)')
    p.add_argument('--press', help='also press the button with these words, to see what it opens')
    p.add_argument('--leave', help='numbers from the last list that are meant to be so: 3,7')
    p.add_argument('--fresh', action='store_true', help='forget the first visit and begin again')
    p.add_argument('--all', action='store_true', help='print everything')
    p.add_argument('--quiet', action='store_true', help='no next step')
    p.add_argument('--json', action='store_true', help='for programs')
    p.add_argument('--not-local', action='store_true', help='allow an address that is not on this computer')
    p.add_argument('--workers', type=int, default=max(1, min(3, (os.cpu_count() or 2) // 2)), help=argparse.SUPPRESS)
    p = sub.add_parser('signin', help='let the user sign in by hand, once')
    p.add_argument('target'); p.add_argument('--project', default='.'); p.add_argument('--not-local', action='store_true')
    p = sub.add_parser('forget', help='delete the session of signin')
    p.add_argument('--project', default='.')
    a = ap.parse_args(argv)
    hints.plain_output()
    if not a.do: ap.print_help(); return 2
    if not Path(a.project).is_dir(): return stop(f'There is no folder {a.project}.')
    try: return dict(look=look, signin=signin, forget=forget)[a.do](a)
    except (Gone, OSError) as e: return stop(f'It stopped: {e}', 'If this happens again, run it with --pages and one page only, and tell the user.')
    except KeyboardInterrupt: return stop('Stopped.')


if __name__ == '__main__': sys.exit(main())
