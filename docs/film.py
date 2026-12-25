"""The film at the top of the README, made with followshot (https://github.com/Chenqiaofou/followshot).

    python3 path/to/followshot/scripts/followshot.py docs/film.py
"""
from pathlib import Path

from followshot import Film

HERE = Path(__file__).resolve().parent
RED, GREEN = '#FF3B30', '#2FB56A'
LOGO = '<rect width="64" height="64" rx="15" fill="#2563EB"/><rect x="20" y="9" width="24" height="46" rx="6.500" fill="none" stroke="#fff" stroke-width="3.500"/><circle cx="32" cy="38" r="4" fill="#fff"/><circle cx="32" cy="38" r="8" fill="none" stroke="#fff" stroke-width="2.200" opacity=".6"/>'
PENCIL = 'M3 13.500V17h3.500L16 7.500 12.500 4 3 13.500zM10.800 5.700l3.500 3.500'
CROSS = 'M4.500 4.500l11 11M15.500 4.500l-11 11'


def film(lang='en'):
    t = (lambda en, zh: zh) if lang == 'zh' else (lambda en, zh: en)
    f = Film('thumbable', t('Every page, usable\nwith one thumb.', '每一页，拇指都点得到。'), accent=('#2563EB', '#6AA5FF'), layout='side', pointer='touch', logo=LOGO, lang=lang)
    s = f.phone(0, 0)

    # ---- a page that is made for a computer: everything on it can slide away together
    s.rect(0, 0, 252, 542, 0, ('#E3E5EA', '#08090B'))
    page = s.add(0, 0, 252, 542)
    page.rect(0, 0, 252, 542, 0, 'bg')
    page.text(16, 84, t('Orders', '订单'), 24, weight=700)
    chips, x = [], 16
    for i, (name, w) in enumerate(zip(t(['All', 'Today', 'Picked up', 'Late'], ['全部', '今天', '已经取走', '晚了']), t([50, 68, 92, 60], [58, 58, 88, 58]))):
        k = page.add(x, 98, w, 32)
        k.rect(0, 0, w, 32, 16, 'accent' if i == 0 else 'hover')
        k.text(w / 2, 21, name, 14, 'white' if i == 0 else 'ink', 600, 'center')
        chips.append(k); x += w + 8
    wide = x - 8

    rows = []
    for i, (what, who, color) in enumerate(((t('Rye loaf', '黑麦面包'), t('Mei, 9:30', '小美，9:30'), '#D98B3A'), (t('Bagels', '贝果'), t('Omar, 10:00', '阿木，10:00'), '#B5654A'), (t('Plum cake', '李子蛋糕'), t('Lena, 11:15', '莉娜，11:15'), '#8A5BC7'))):
        r = page.add(12, 146 + i * 78, 228, 70)
        r.rect(0, 0, 228, 70, 14, 'panel', 'line', 1)
        r.circle(32, 35, 16, color)
        r.path(22, 25, 'M3 12c0-6 4-9 7-9s7 3 7 9c0 3-2 5-7 5s-7-2-7-5zM7 8l2 3M11 7l2 3', 'none', '#FFFFFF', 1.700, 20, 20)
        r.text(58, 31, what, 15, weight=650); r.text(58, 50, who, 12.500, 'sub')
        tools = []
        for n, (d, c) in enumerate(((PENCIL, 'sub'), (CROSS, 'sub'))):
            b = r.add(182 + n * 18, 26, 18, 18)
            b.path(1, 1, d, 'none', c, 1.900, 16, 16, )
            tools.append(b)
        big = []
        for n, (d, c) in enumerate(((PENCIL, 'accent'), (CROSS, 'sub'))):
            b = r.add(138 + n * 44, 15, 40, 40)
            b.rect(0, 0, 40, 40, 11, 'hover')
            b.path(10, 10, d, 'none', c, 1.900, 20, 20)
            big.append(b)
        rows.append((r, tools, big))

    new = s.add(12, 462, 228, 46)
    new.rect(0, 0, 228, 46, 14, 'accent')
    new.text(114, 29, t('New order', '新订单'), 16, 'white', 650, 'center')
    bar = s.add(0, 480, 252, 62)
    bar.rect(0, 0, 252, 62, 0, 'side'); bar.line(0, 0, 252, 0, 'line', 1)
    bar.rect(14, 9, 224, 32, 11, 'hover')
    bar.icon(24, 17, 'lock', 15, 'sub'); bar.text(126, 30, 'crumb.app', 13.500, 'ink', 500, 'center')

    # ---- the best of it first, while the name is still there: crooked, sliding, and then all of it falls into place
    def badge(color, mark):
        b = f.add(222, -8, 48, 48)
        b.circle(24, 24, 22, '#FFFFFF'); b.circle(24, 24, 19, color); b.path(12, 12, mark, 'none', '#FFFFFF', 3.200, 24, 24)
        return b
    bad, good = badge(RED, 'M6 6l12 12M18 6l-12 12'), badge(GREEN, 'M5 12.500l5 5 9-10.500')
    def tidy(delay):  # and back again
        for k, to in ((chips[2], 16), (chips[3], 16 + chips[2].w + 8)): k.to(dx=to - k.x, dy=40, delay=delay, time=.4)
        for r, tools, big in rows:
            r.to(dy=40, delay=delay, time=.4)
            for b in tools: b.hide(delay=delay)
            for b in big: b.show('pop', delay=delay + .05)
        new.to(dy=-38, delay=delay, time=.4)
    page.to(dx=-(wide + 14 - 252), delay=.15, time=.55)
    page.to(dx=0, delay=.75, time=.45)
    page.to(dx=-52, delay=1.250, time=.35)
    page.to(dx=0, delay=1.650, time=.25)
    tidy(1.850)
    bad.hide(delay=1.850); good.show('pop', delay=2.050)
    f.wait(3.300)

    # ---- what goes wrong
    f.page(t('Before, the page\nslid away.', '原来一碰，\n整页左右晃。'))
    good.hide()
    for k in chips[2:]: k.to(dx=0, dy=0, time=.35)
    for r, tools, big in rows:
        r.to(dy=0, time=.35)
        for b in tools: b.show('fade', delay=.1)
        for b in big: b.hide()
    new.to(dy=0, time=.35)
    f.drag(page, -(wide + 14 - 252), 0, time=.9, see=(-60, 60, 390, 300), at=(.62, .38), lift=False)
    f.wait(.900)
    page.to(dx=0, time=.35)
    f.wait(.400)

    f.page(t('You aimed for edit\nand hit delete.', '想点修改，\n点成删除。'))
    r, tools, big = rows[1]
    f.tap(tools[1], at=(.15, .7), see=(84, 206, 200, 130))
    gone = s.add(46, 246, 160, 36)
    gone.rect(0, 0, 160, 36, 18, '#1C1C1E'); gone.text(80, 23, t('Order deleted', '订单删掉了'), 14, 'white', 600, 'center')
    r.hide(delay=.15); gone.show('pop', delay=.3)
    f.wait(1.500)

    f.page(t('And the main button\nwas under the browser.', '主按钮被\n浏览器挡住。'))
    gone.hide()
    r.show('fade', delay=.2)
    f.tap(new, at=(.62, .72), see=(-20, 380, 310, 180), press=False)
    f.wait(1.200)

    # ---- found
    f.page(t('thumbable finds them,\nline by line.', 'thumbable\n量出毛病，\n指出哪一行。'))
    rings, labels = [], []
    boxes = [(9 + 9, 9 + 92, 238, 44), (9 + 186, 9 + 244, 46, 36), (9 + 6, 9 + 455, 240, 56)]
    said = [t('94 px too wide', '宽出 94 像素'), t('18 px small', '只有 18 像素'), t('82 px too low', '低了 82 像素')]
    code = ['app.css:12', 'Row.jsx:31', 'app.css:4']
    top, low = (-34, 66, 330, 262), (-34, 330, 330, 262)
    for i, (x, y, w, h) in enumerate(boxes):
        f.look((top, (30, 190, 260, 170), low)[i], time=.6)
        g = f.add(x, y, w, h)
        g.rect(0, 0, w, h, 12, 'none', RED, 2.500)
        g.circle(0, 0, 11, RED); g.text(0, 4.800, str(i + 1), 13, '#FFFFFF', 700, align='center')
        n = f.add(x + w - 112, y + h - 7, 120, 24)
        n.rect(0, 0, 120, 24, 12, RED)
        a, b = n.text(60, 17, said[i], 13.500, '#FFFFFF', 650, 'center'), n.text(60, 17, code[i], 13.500, '#FFFFFF', 650, 'center')
        rings.append(g.show('pop', delay=.45)); n.show('pop', delay=.65)
        a.to(opacity=0, delay=1.450, time=.2); b.start(opacity=0).to(opacity=1, delay=1.550, time=.2)
        labels.append(n)
        f.wait(2.300)

    # ---- mended
    f.page(t('Your agent mends them,\none by one.', 'AI 一个个\n修好。'))
    f.look(top, time=.6)
    def mend(i, at): rings[i].hide('fade', delay=at); labels[i].hide('fade', delay=at)
    mend(0, .7)
    for k, to in ((chips[2], 16), (chips[3], 16 + chips[2].w + 8)): k.to(dx=to - k.x, dy=40, delay=.7, time=.5)
    for r, tools, big in rows: r.to(dy=40, delay=.7, time=.5)
    for x in (rings[1], labels[1]): x.to(dy=40, delay=.7, time=.5)
    mend(1, 1.800)
    for r, tools, big in rows:
        for b in tools: b.hide(delay=1.800)
        for b in big: b.show('pop', delay=1.850)
    f.wait(2.800)
    f.look(low, time=.6)
    mend(2, .7)
    new.to(dy=-38, delay=.7, time=.5)
    f.wait(1.400)
    f.tap(new, at=(.72, .6), still=True)
    f.wait(.300)

    f.page(t('Then it looks again:\nnothing left.', '再量一遍：\n一个不剩。'))
    f.look((-44, 76, 350, 270), time=.7)
    done = f.notice(-24, 184, t('3 found, 3 fixed', '找到 3 处，修好 3 处'), t('The computer looks as before', '电脑上和原来一样'), icon='check').show('slide', delay=.3)
    f.wait(2.400)
    done.hide()
    f.wait(.500)
    return f


if __name__ == '__main__':
    film().save(HERE / 'film')
    film('zh').save(HERE / 'film-zh')
