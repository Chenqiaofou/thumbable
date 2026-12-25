"""The small moving pictures in the README, one for each kind of fault: first what goes wrong, then the same after the repair.

    python3 docs/pictures.py
"""
from pathlib import Path

HERE = Path(__file__).resolve().parent
BLUE, RED, GREEN, INK, SOFT, FAINT, LINE = '#2563EB', '#FF3B30', '#2FB56A', '#1D1D1F', '#B9C0CC', '#E4E8EF', '#D5DAE3'
SECONDS = 7  # 0 to 46 %: wrong. 52 to 97 %: mended
FONT = '-apple-system,BlinkMacSystemFont,&quot;Segoe UI&quot;,Roboto,&quot;PingFang SC&quot;,&quot;Microsoft YaHei&quot;,sans-serif'


def rect(x, y, w, h, r=4, fill=SOFT, more=''): return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{fill}"{" " + more if more else ""}/>'
def g(cls, inside, x=None, y=None): return (f'<g transform="translate({x} {y})">' if x is not None else '') + f'<g class="{cls}">{inside}</g>' + ('</g>' if x is not None else '')
def icon(d, color=INK, width=2): return f'<path d="{d}" fill="none" stroke="{color}" stroke-width="{width}" stroke-linecap="round" stroke-linejoin="round"/>'
def row(y, w=74): return rect(14, y, 28, 28, 9, FAINT) + rect(50, y + 5, w, 7, 3.500, SOFT) + rect(50, y + 17, w * .6, 6, 3, FAINT)
def view(x, y, w, h): return f'<svg x="{x}" y="{y}" width="{w}" height="{h}"><rect width="{w}" height="{h}" rx="12" fill="#F2B66D"/><circle cx="{w * .3:.0f}" cy="{h * .36:.0f}" r="12" fill="#FFF3DF"/><path d="M0 {h - 12}V{h - 20}L{w * .3:.0f} {h - 42}l{w * .24:.0f} 20 {w * .2:.0f}-14 {w * .26:.0f} 20v4a12 12 0 0 1-12 12H12a12 12 0 0 1-12-12z" fill="#C9813A"/></svg>'
def text(x, y, s, size=13, fill=INK, weight=600, anchor='start'): return f'<text x="{x}" y="{y}" font-family="{FONT}" font-size="{size}" font-weight="{weight}" fill="{fill}" text-anchor="{anchor}">{s}</text>'


PEN, BIN = 'M1 8.500V11h2.500L10.500 4 8 1.500 1 8.500z', 'M1.500 3h9M4 3V1.500h4V3M2.500 3l.6 8h5.800l.6-8'


def moves(name, steps, ease='ease-in-out'):
    """steps: percent -> css. The last one is also the first."""
    return f'@keyframes {name}{{' + ''.join(f'{k}%{{{v}}}' for k, v in steps.items()) + f'}}.{name}{{animation:{name} {SECONDS}s {ease} infinite}}'


def shift(name, *steps): return moves(name, {k: f'transform:translate({x}px,{y}px)' for k, x, y in steps})
def seen(name, *steps): return moves(name, {k: f'opacity:{o}' for k, o in steps})


def finger(*steps):
    """(percent, x, y, pressed). It is only there between the first and the last step of each half."""
    css = {0: 'opacity:0;transform:translate(150px,190px)'}
    for k, x, y, p in steps: css[k] = f'opacity:{0 if p is None else 1};transform:translate({x}px,{y}px) scale({.8 if p else 1})'
    css[100] = 'opacity:0;transform:translate(150px,190px)'
    return moves('f', css), '<g class="f"><circle r="13" fill="#1D1D1F" opacity=".28"/><circle r="13" fill="none" stroke="#fff" stroke-width="1.500" opacity=".8"/></g>'


HALF = dict(ill=seen('ill', (0, 1), (46, 1), (50, 0), (97, 0), (100, 1)), well=seen('well', (0, 0), (47, 0), (52, 1), (97, 1), (100, 0)))
BAR = rect(0, 146, 190, 60, 0, '#F4F6F9') + rect(0, 146, 190, 1, 0, LINE) + rect(14, 154, 162, 25, 9, FAINT) + text(95, 171, 'my-app.com', 11.500, INK, 500, 'middle') + rect(62, 188, 66, 4, 2, INK)


def scenes():
    out = {}
    # the page slides sideways
    f, hand = finger((8, 150, 110, None), (12, 150, 110, 1), (24, 92, 110, 1), (34, 92, 110, 1), (40, 150, 110, 0), (44, 150, 110, None), (60, 150, 130, None), (64, 150, 130, 1), (74, 92, 130, 1), (80, 92, 130, 1), (86, 150, 130, 0), (90, 150, 130, None))
    chips = [rect(0, 0, w, 24, 12, BLUE if i == 0 else FAINT) for i, w in enumerate((42, 52, 60, 48))]
    out['slide'] = dict(top=True, css=f + shift('p', (0, 0, 0), (12, 0, 0), (24, -58, 0), (34, -58, 0), (42, 0, 0), (64, 0, 0), (72, -4, 0), (84, 0, 0), (100, 0, 0)) + shift('c3', (0, 0, 0), (46, 0, 0), (52, -106, 30), (97, -106, 30), (100, 0, 0)) + shift('c4', (0, 0, 0), (46, 0, 0), (52, -106, 30), (97, -106, 30), (100, 0, 0)) + shift('d', (0, 0, 0), (46, 0, 0), (52, 0, 30), (97, 0, 30), (100, 0, 0)),
                        screen=rect(0, 0, 190, 240, 0, '#C4CBD8') + g('p', rect(0, 0, 190, 240, 0, '#fff') + rect(14, 22, 78, 12, 6, INK) + f'<g transform="translate(14 46)">{chips[0]}</g><g transform="translate(62 46)">{chips[1]}</g>' + g('c3', chips[2], 120, 46) + g('c4', chips[3], 186, 46) + g('d', row(84) + row(126) + row(168))), hand=hand)
    # too small for a finger
    f, hand = finger((8, 120, 160, None), (18, 158, 75, 0), (22, 158, 75, 1), (26, 158, 75, 0), (40, 158, 75, 0), (44, 158, 75, None), (58, 120, 160, None), (68, 127, 73, 0), (72, 127, 73, 1), (76, 127, 73, 0), (88, 127, 73, 0), (92, 127, 73, None))
    small = lambda y: f'<g transform="translate(143 {y + 8})">{icon(PEN)}</g><g transform="translate(161 {y + 8})">{icon(BIN)}</g>'
    big = lambda y: rect(110, y - 3, 34, 34, 10, FAINT) + f'<g transform="translate(121 {y + 8})">{icon(PEN)}</g>' + rect(148, y - 3, 34, 34, 10, FAINT) + f'<g transform="translate(159 {y + 8})">{icon(BIN)}</g>'
    rows = ''.join(rect(14, y, 28, 28, 9, FAINT) + rect(50, y + 5, 52, 7, 3.500, SOFT) + rect(50, y + 17, 32, 6, 3, FAINT) for y in (58, 102, 146))
    out['small'] = dict(top=True, css=f + seen('oops', (0, 0), (21, 0), (24, 1), (42, 1), (46, 0), (100, 0)) + seen('yes', (0, 0), (71, 0), (74, 1), (90, 1), (96, 0), (100, 0)),
                        screen=rect(0, 0, 190, 240, 0, '#fff') + rect(14, 22, 78, 12, 6, INK) + rows + g('ill', ''.join(small(y) for y in (58, 102, 146)) + g('oops', rect(138, 60, 41, 24, 7, 'none', f'stroke="{RED}" stroke-width="2.500"'))) + g('well', ''.join(big(y) for y in (58, 102, 146)) + g('yes', rect(110, 55, 34, 34, 10, BLUE) + f'<g transform="translate(121 66)">{icon(PEN, "#fff")}</g>')), hand=hand)
    # cut off
    out['cut'] = dict(top=True, css=shift('w', (0, 0, 0), (46, 0, 0), (54, -120, 30), (97, -120, 30), (100, 0, 0)) + shift('d', (0, 0, 0), (46, 0, 0), (54, 0, 30), (97, 0, 30), (100, 0, 0)) + seen('edge', (0, 0), (10, 0), (16, 1), (22, .3), (28, 1), (34, .3), (40, 1), (46, 0), (100, 0)),
                      screen=rect(0, 0, 190, 240, 0, '#fff') + rect(14, 20, 162, 52, 12, FAINT) + '<g transform="translate(95 46)">' + icon('M-16 8c0-13 7-17 16-17s16 4 16 17zM-6-3l3 5M4-3l3 5', SOFT, 2.500) + '</g>' + text(14, 102, 'Blueberry', 25, INK, 700) + g('w', text(134, 102, 'muffins', 25, INK, 700)) + g('d', rect(14, 118, 150, 7, 3.500, SOFT) + rect(14, 132, 118, 7, 3.500, SOFT) + rect(14, 150, 82, 26, 9, BLUE)) + g('edge', rect(178, 80, 12, 30, 0, RED, 'opacity=".85"')), hand='')
    # squeezed
    column = ''.join(rect(136, 60 + i * 15, w, 7, 3.500, SOFT) for i, w in enumerate((38, 30, 36, 22, 38, 33, 28, 36, 20)))
    out['squeeze'] = dict(top=True, css=seen('mark', (0, 0), (10, 0), (15, 1), (42, 1), (46, 0), (100, 0)),
                          screen=rect(0, 0, 190, 240, 0, '#fff') + rect(14, 22, 78, 12, 6, INK) + g('ill', view(14, 50, 112, 100) + column + g('mark', rect(131, 53, 48, 140, 9, 'none', f'stroke="{RED}" stroke-width="2.500"'))) + g('well', view(14, 50, 162, 74) + rect(14, 138, 160, 8, 4, SOFT) + rect(14, 154, 148, 8, 4, SOFT) + rect(14, 170, 96, 8, 4, SOFT)), hand='')
    # under the bar of the browser
    f, hand = finger((8, 150, 60, None), (18, 126, 156, 0), (22, 126, 156, 1), (26, 126, 156, 0), (40, 126, 156, 0), (44, 126, 156, None), (58, 150, 60, None), (68, 132, 122, 0), (72, 132, 122, 1), (76, 132, 122, 0), (88, 132, 122, 0), (92, 132, 122, None))
    out['bar'] = dict(top=False, css=f + shift('b', (0, 0, 0), (46, 0, 0), (54, 0, -38), (97, 0, -38), (100, 0, 0)) + seen('oops', (0, 0), (21, 0), (24, 1), (42, 1), (46, 0), (100, 0)) + seen('yes', (0, 0), (71, 0), (73, .35), (80, 0), (100, 0)),
                      screen=rect(0, -40, 190, 260, 0, '#fff') + row(-6) + row(34) + g('b', rect(14, 136, 162, 34, 11, BLUE) + text(95, 158, 'Save', 14, '#fff', 650, 'middle') + g('yes', rect(14, 136, 162, 34, 11, '#fff'))) + BAR + g('oops', rect(14, 154, 162, 25, 9, 'none', f'stroke="{RED}" stroke-width="2.500"')), hand=hand)
    # an iPhone zooms in
    f, hand = finger((6, 150, 170, None), (14, 128, 95, 0), (17, 128, 95, 1), (20, 128, 95, 0), (26, 128, 95, None), (57, 150, 170, None), (66, 128, 95, 0), (69, 128, 95, 1), (72, 128, 95, 0), (80, 128, 95, None))
    field = lambda y, s: rect(14, y, 162, 30, 8, '#fff', f'stroke="{LINE}" stroke-width="1.500"') + text(24, y + 19.500, s, 12, '#8A92A0', 400)
    out['zoom'] = dict(top=True, css=f + moves('z', {0: 'transform:scale(1)', 19: 'transform:scale(1)', 26: 'transform:translate(-14px,-34px) scale(1.480)', 46: 'transform:translate(-14px,-34px) scale(1.480)', 52: 'transform:scale(1)', 100: 'transform:scale(1)'}) + seen('ring', (0, 0), (18, 0), (20, 1), (46, 1), (50, 0), (70, 0), (72, 1), (96, 1), (100, 0)),
                       screen=rect(0, 0, 190, 240, 0, '#fff') + g('z', text(14, 38, 'Sign up', 20, INK, 700) + rect(14, 54, 40, 7, 3.500, SOFT) + field(68, '') + rect(14, 112, 52, 7, 3.500, SOFT) + field(126, '') + g('ring', rect(14, 68, 162, 30, 8, 'none', f'stroke="{BLUE}" stroke-width="2.500"') + rect(24, 76, 1.800, 14, 0, BLUE)) + rect(14, 172, 162, 30, 9, BLUE)), hand=hand)
    # only under a mouse
    f, hand = finger((26, 150, 190, None), (32, 134, 80, 0), (35, 134, 80, 1), (38, 134, 80, 0), (44, 134, 80, None), (57, 150, 190, None), (66, 127, 74, 0), (69, 127, 74, 1), (72, 127, 74, 0), (86, 127, 74, 0), (92, 127, 74, None))
    arrow = '<path d="M0 0v17l4.500-4 3 7 3.500-1.500-3-7h6z" fill="#1D1D1F" stroke="#fff" stroke-width="1.500"/>'
    two = lambda y: rect(110, y - 3, 34, 34, 10, FAINT) + f'<g transform="translate(121 {y + 8})">{icon(PEN)}</g>' + rect(148, y - 3, 34, 34, 10, FAINT) + f'<g transform="translate(159 {y + 8})">{icon(BIN)}</g>'
    out['hover'] = dict(top=True, css=f + moves('m', {0: 'opacity:0;transform:translate(178px,190px)', 4: 'opacity:1;transform:translate(178px,170px)', 10: 'opacity:1;transform:translate(126px,76px)', 18: 'opacity:1;transform:translate(126px,76px)', 24: 'opacity:1;transform:translate(184px,150px)', 27: 'opacity:0;transform:translate(184px,150px)', 100: 'opacity:0;transform:translate(178px,190px)'}) + seen('show', (0, 0), (9, 0), (10.500, 1), (20, 1), (21.500, 0), (100, 0)) + seen('oops', (0, 0), (34, 0), (36, 1), (45, 1), (47, 0), (100, 0)) + seen('yes', (0, 0), (68, 0), (71, 1), (90, 1), (96, 0), (100, 0)),
                        screen=rect(0, 0, 190, 240, 0, '#fff') + rect(14, 22, 78, 12, 6, INK) + rows + g('show', two(58)) + g('oops', rect(110, 55, 72, 34, 10, 'none', f'stroke="{RED}" stroke-width="2.500" stroke-dasharray="5 5"')) + g('well', ''.join(two(y) for y in (58, 102, 146)) + g('yes', rect(110, 55, 34, 34, 10, BLUE) + f'<g transform="translate(121 66)">{icon(PEN, "#fff")}</g>')) + g('m', arrow), hand=hand)
    # a window higher than the screen
    f, hand = finger((8, 130, 140, None), (12, 130, 140, 1), (20, 130, 70, 1), (22, 130, 70, None), (26, 130, 140, None), (29, 130, 140, 1), (37, 130, 70, 1), (40, 130, 70, None), (57, 130, 110, None), (61, 130, 110, 1), (70, 130, 80, 1), (73, 130, 80, None), (78, 150, 190, None), (84, 142, 172, 0), (87, 142, 172, 1), (90, 142, 172, 0), (95, 142, 172, None))
    fields = ''.join(rect(26, y, 34, 6, 3, SOFT) + rect(26, y + 11, 138, 26, 7, '#fff', f'stroke="{LINE}" stroke-width="1.500"') for y in (-20, 30, 80, 130))
    out['window'] = dict(top=False, css=f + shift('n', (0, 0, 0), (12, 0, 0), (18, 0, -3), (22, 0, 0), (100, 0, 0)) + shift('q', (0, 0, 0), (61, 0, 0), (70, 0, -28), (97, 0, -28), (100, 0, 0)) + seen('yes', (0, 0), (86, 0), (88, .35), (94, 0), (100, 0)) + seen('oops', (0, 0), (20, 0), (22, 1), (28, 1), (30, .2), (36, .2), (39, 1), (46, 1), (48, 0), (100, 0)),
                         screen=rect(0, -40, 190, 260, 0, '#8E96A5') + g('ill', g('n', rect(14, -80, 162, 330, 0, '#fff') + fields + rect(26, 186, 138, 30, 9, BLUE) + text(95, 206, 'Save', 12.500, '#fff', 650, 'middle')) + g('oops', rect(18, 180, 154, 40, 12, 'none', f'stroke="{RED}" stroke-width="2.500"'))) + g('well', rect(14, -80, 162, 276, 16, '#fff') + '<clipPath id="k"><rect x="14" y="-40" width="162" height="190"/></clipPath><g clip-path="url(#k)">' + g('q', fields) + '</g>' + rect(14, 150, 162, 1, 0, LINE) + rect(26, 158, 64, 28, 9, FAINT) + rect(98, 158, 66, 28, 9, BLUE) + text(131, 177, 'Save', 12.500, '#fff', 650, 'middle') + g('yes', rect(98, 158, 66, 28, 9, '#fff'))), hand=hand)
    # a table
    f, hand = finger((8, 150, 110, None), (12, 150, 110, 1), (24, 84, 110, 1), (34, 84, 110, 1), (40, 150, 110, 0), (44, 150, 110, None), (58, 150, 110, None), (62, 150, 110, 1), (73, 84, 110, 1), (82, 84, 110, 1), (89, 150, 110, 0), (93, 150, 110, None))
    cells = rect(0, 0, 256, 24, 0, FAINT) + ''.join(rect(x + 8, 8 + y * 26, 34 if y else 28, 7, 3.500, SOFT if y else '#8A92A0') for x in (0, 64, 128, 192) for y in range(5)) + ''.join(rect(0, 24 + y * 26, 256, 1, 0, LINE) for y in range(5))
    out['table'] = dict(top=True, css=f + shift('p', (0, 0, 0), (12, 0, 0), (24, -66, 0), (34, -66, 0), (42, 0, 0), (100, 0, 0)) + shift('t', (0, 0, 0), (62, 0, 0), (73, -94, 0), (82, -94, 0), (90, 0, 0), (100, 0, 0)),
                        screen=rect(0, 0, 190, 240, 0, '#C4CBD8') + g('p', rect(0, 0, 190, 240, 0, '#fff') + rect(14, 22, 78, 12, 6, INK) + rect(14, 44, 150, 7, 3.500, SOFT) + g('ill', f'<g transform="translate(14 66)">{cells}</g>') + g('well', '<clipPath id="k"><rect x="14" y="66" width="162" height="128" rx="10"/></clipPath><g clip-path="url(#k)"><g transform="translate(14 66)">' + g('t', cells) + '</g></g>' + rect(14, 66, 162, 128, 10, 'none', f'stroke="{LINE}" stroke-width="1.500"'))), hand=hand)
    return out


WORDS = dict(  # what stands under it, the most important first
    slide=('The page slides sideways', '整页左右晃'), small=('Buttons no thumb can hit', '按钮太小，点不准'), bar=('Save is under the browser bar', '「保存」被浏览器挡住'),
    cut=('Words that are cut off', '字被切掉'), window=('Windows higher than the screen', '弹窗比屏幕还高'), squeeze=('Text squeezed into a strip', '字挤成一竖条'),
    hover=('Buttons only a mouse can find', '只有鼠标才找得到的按钮'), zoom=('Fields that make an iPhone zoom', '一点输入框，整页就放大'), table=('Tables that pull the page along', '表格撑破页面'))


def draw(name, s, words):
    css = ''.join(HALF.values()) + s['css']
    badge = f'<g transform="translate(245 {24 if s["top"] else 186})">' + g('ill', f'<circle r="15" fill="{RED}" stroke="#fff" stroke-width="3"/><path d="M-5-5l10 10M5-5l-10 10" stroke="#fff" stroke-width="3" stroke-linecap="round"/>') + g('well', f'<circle r="15" fill="{GREEN}" stroke="#fff" stroke-width="3"/><path d="M-6 .5l4 4.500 8-9" fill="none" stroke="#fff" stroke-width="3" stroke-linecap="round" stroke-linejoin="round"/>') + '</g>'
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 252" width="300" height="252"><style>{css}'
            '@media (prefers-reduced-motion:reduce){*{animation:none!important}.well,.f,.m,.show,.oops,.yes{opacity:0}}</style>'
            f'<clipPath id="card"><rect width="300" height="252" rx="16"/></clipPath><clipPath id="up"><rect width="300" height="210"/></clipPath><clipPath id="s"><rect x="0" y="{0 if s["top"] else -80}" width="190" height="{240 if s["top"] else 284}" rx="24"/></clipPath>'
            f'<g clip-path="url(#card)"><rect width="300" height="252" fill="#fff"/><g clip-path="url(#up)"><rect width="300" height="210" fill="#E8ECF4"/>'
            f'<g transform="translate(55 {24 if s["top"] else -4})"><rect x="-6" y="{-6 if s["top"] else -86}" width="202" height="{260 if s["top"] else 296}" rx="30" fill="#0B0B0D"/><g clip-path="url(#s)">{s["screen"]}</g>{s["hand"]}</g>{badge}</g>{text(150, 237, words, 16, INK, 650, "middle")}</g></svg>')


if __name__ == '__main__':
    out = HERE / 'kinds'
    out.mkdir(exist_ok=True)
    for name, s in scenes().items():
        for end, words in zip(('', '-zh'), WORDS[name]): (out / f'{name}{end}.svg').write_text(draw(name, s, words), encoding='utf-8')
    print(f'{len(scenes())} pictures in {out}, {sum(p.stat().st_size for p in out.glob("*.svg")) // 1000} KB')
