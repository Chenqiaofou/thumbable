"""The pictures: one sheet with numbers for whoever mends it, and one page with two phones, before and after, for the user."""
import base64
import html
import json
from pathlib import Path

import hints
from visit import SIZES

HERE = Path(__file__).resolve().parent
SIZE = {s['id']: s for s in SIZES}


def data(folder, name):
    try: return 'data:image/webp;base64,' + base64.b64encode((folder / name).read_bytes()).decode()
    except (OSError, TypeError): return None


def views(state):
    """Every picture: (page, size, what is open) -> the names of its files."""
    out = {}
    for page in state['results']:
        for k, v in page['phone']['shots'].items():
            size, what = k.split('|', 1)
            out[page['label'], size, what] = v
    return dict(sorted(out.items(), key=lambda x: (x[0][2] != 'page', hints.ORDER.index(x[0][1]))))


def marks(problems, key):
    """[(number, box, how many numbers are already at this corner)] on one picture. One number is enough for things that sit on each other."""
    out = []
    for n, p in enumerate(problems, 1):
        some = 0
        for f in p['found']:
            if (f['page'], f['size'], f['state']) == key and f.get('rect') and some < 4 and not any(near(f['rect'], r) for m, r, _ in out if m == n): out.append((n, f['rect'], sum(near(f['rect'], r) for _, r, _ in out))); some += 1
    return out


def near(a, b): return abs(a[0] - b[0]) < 24 and abs(a[1] - b[1]) < 24


def sheet(tab, folder, state, path, most=8):
    """The screens on which something is wrong, with the numbers of the list. Returns how many are on it."""
    rest, some = [(k, v, marks(state['problems'], k)) for k, v in views(state).items()], []
    todo = {n for _, _, ms in rest for n, _, _ in ms}
    while todo and len(some) < most:  # the fewest pictures that show every number
        best = max(rest, key=lambda x: (len({n for n, _, _ in x[2]} & todo), x[0][1] == 'usual'))
        some.append(best); rest.remove(best)
        todo -= {n for n, _, _ in best[2]}
    if not some: some = rest[:most]
    if not some: return 0
    cells = []
    for (page, size, what), v, ms in some:
        s = SIZE[size]; w, hh = s['w'], s['h']
        k = (330 if size != 'sideways' else 560) / w
        over = min(v['w'], w * 1.55) if v['w'] > w else w
        h = min(v['h'], max(hh, min(hh * 2.6, max([r[1] + min(r[3], 200) + 40 for _, r, _ in ms] or [0])))) if what == 'page' else hh
        dots = ''.join(f'<div class=m style="left:{(r[0] - 3) * k:.0f}px;top:{(r[1] - 3) * k:.0f}px;width:{(min(r[2], over - r[0]) + 6) * k:.0f}px;height:{(min(r[3], h - r[1]) + 6) * k:.0f}px"><b style="left:{(-8 if r[0] > 8 else 4) + 25 * up}px">{n}</b></div>' for n, r, up in ms if r[1] < h)
        bars = f'<img style="position:absolute;left:0;top:0;width:{w * k:.0f}px" src="{data(folder, v["bars"])}">' if v.get('bars') else ''
        shade = f'<div style="position:absolute;left:{w * k:.0f}px;top:0;bottom:0;right:0;background:repeating-linear-gradient(45deg,#ff3b3026 0 8px,#ff3b300d 8px 16px);border-left:2px dashed #ff3b30"></div>' if over > w else ''
        fold = f'<div style="position:absolute;left:0;width:{w * k:.0f}px;top:{hh * k:.0f}px;border-top:2px dotted #0a84ff"></div>' if h > hh + 4 else ''
        name = f'{page} · {s["w"]} px' + ('' if what == 'page' else f' · {what[6:]}')
        cells.append(f'<figure style="width:{over * k:.0f}px"><figcaption>{html.escape(name)}</figcaption><div style="position:relative"><div class=s style="width:{over * k:.0f}px;height:{h * k:.0f}px"><img style="width:{v["w"] * k:.0f}px" src="{data(folder, v["page"])}">{bars}{shade}{fold}</div>{dots}</div></figure>')
    doc = '''<!doctype html><meta charset=utf-8><style>body{margin:0;padding:20px;background:#6e6e73;display:flex;flex-wrap:wrap;gap:22px;align-items:flex-start;width:1540px;box-sizing:border-box}figure{margin:0}figcaption{font:600 15px -apple-system,"Segoe UI",sans-serif;color:#fff;padding:0 0 6px}.s{position:relative;overflow:hidden;border-radius:10px;background:#fff}.s img{display:block}
.m{position:absolute;border:2px solid #ff3b30;border-radius:6px;box-sizing:border-box}b{position:absolute;top:-12px;background:#ff3b30;color:#fff;font:700 13px/22px -apple-system,"Segoe UI",sans-serif;min-width:22px;text-align:center;border-radius:11px;padding:0 4px;box-sizing:border-box}</style>''' + ''.join(cells)
    tab.resize(1540, 400)
    tab.js(f'document.open();document.write({json.dumps(doc)});document.close();Promise.all([...document.images].map(i=>i.decode().catch(()=>0))).then(()=>1)', wait=60)
    w, h = 1540, tab.js('document.body.getBoundingClientRect().height')
    path.write_bytes(base64.b64decode(tab.shot(clip=(0, 0, w, h), scale=min(1, 2400 / h), beyond=True)))
    return len(some)


def page(folder, before, now, diff, path):
    """before-after.html: one file that can be opened with a double click."""
    a, b, pics, out, at = views(before), views(now), [], [], {}

    def pic(name):
        got = name and data(folder, name)
        if not got: return None
        pics.append(got)
        return len(pics) - 1

    def one(v): return dict(p=pic(v['page']), b=pic(v.get('bars')), w=v['w'], h=v['h'])
    for k in a:
        if k not in b: continue
        ms = marks(before['problems'], k)
        if not ms and (k[1] != 'usual' or k[2] != 'page'): continue
        at[k] = len(out)
        out.append(dict(page=k[0], size=k[1], open=k[2][6:] if k[2] != 'page' else '', a=one(a[k]), b=one(b[k]), marks=[dict(n=n, r=r, up=up) for n, r, up in ms]))
    if not out: return False
    cards = dict(fixed=[], left=[])
    number = {id(p): n for n, p in enumerate(before['problems'], 1)}
    for p, kind in [(p, 'fixed') for p in diff['fixed']] + [(p, 'left') for p in diff['left']]:
        en, zh = hints.title(p)
        f = next((f for f in p['found'] if (f['page'], f['size'], f['state']) in at and f.get('rect')), p['found'][0])
        cards[kind].append(dict(en=en, zh=zh, view=at.get((f['page'], f['size'], f['state'])), r=f.get('rect'), r2=f.get('rect2'), wide=p['kind'] == 'wide', n=number.get(id(p)), sizes=p['sizes'] if p['kind'] != 'viewport' else list(SIZE), gone=p.get('gone', False), mouse=p['kind'] == 'hover'))
    desk = []
    was = {r['label']: r for r in before['results']}
    for r in now['results'][:6]:
        o = was.get(r['label'])
        if o and o['desk'].get('shot') and r['desk'].get('shot'): desk.append(dict(page=r['label'], a=pic(o['desk']['shot']), b=pic(r['desk']['shot']), size=o['desk']['size'], size2=r['desk']['size'], changed=sum(1 for d in diff['desk'] if d['page'] == r['label'])))
    blob = json.dumps(dict(views=out, pics=pics, pages=len(now['results']), desk=desk, sizes={s['id']: [s['w'], s['h']] for s in SIZES}, **cards), ensure_ascii=False).replace('</', '<\\/')
    path.write_text((HERE / 'report.html').read_text(encoding='utf-8').replace('/*DATA*/null', blob), encoding='utf-8')
    return True
