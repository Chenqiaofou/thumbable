// Runs inside the page that is looked at. It measures. What it changes for a moment, to try something, it puts back.
(() => {
if (window.__thumb) return;
const O = {els: [], was: null}, ids = new WeakMap();
Object.defineProperty(window, '__thumb', {value: O, enumerable: false, configurable: true});
const css = (el, p) => getComputedStyle(el, p);
const root = () => document.scrollingElement || document.documentElement;
const W = () => document.documentElement.clientWidth, H = () => innerHeight;

// ---------------------------------------------------------------- small helpers
const id = el => { if (!ids.has(el)) { ids.set(el, O.els.length); O.els.push(el); } return ids.get(el); };
const up = el => el.assignedSlot || el.parentElement || (el.getRootNode() instanceof ShadowRoot ? el.getRootNode().host : null);
const kids = el => el.shadowRoot ? [...el.shadowRoot.children, ...el.children] : [...el.children];
const SKIP = new Set(['SCRIPT', 'STYLE', 'NOSCRIPT', 'TEMPLATE', 'HEAD', 'META', 'LINK', 'TITLE', 'VITE-ERROR-OVERLAY', 'NEXTJS-PORTAL', 'OPTION', 'OPTGROUP', 'DATALIST', 'AREA', 'MAP', 'PARAM', 'SOURCE', 'TRACK']);
function* walk(el) { if (SKIP.has(el.tagName)) return; yield el; if (el.tagName === 'IFRAME' || el.tagName === 'OBJECT' || el.localName === 'svg') return; for (const k of kids(el)) yield* walk(k); }
function path(el) { const out = []; for (let e = el; e && e !== document.documentElement; e = up(e)) { const p = e.parentNode; out.unshift(p ? [...p.children].indexOf(e) : 0); } return out.join('/'); }
const words = s => (s || '').replace(/\s+/g, ' ').trim();
const cls = el => words(typeof el.className === 'string' ? el.className : el.getAttribute('class') || '');
// classes that say how it looks, not what it is: a rule for them would change half of the app
const COMMON = /^((d|flex|grid|inline|align|justify|items|order|col|row|gap|w|h|fs|fw|lh|bg|border|rounded|shadow|position|float|overflow|[mp][xytrblse]?)-.+|text-(start|end|left|right|center|muted|primary|secondary|white|dark|light|body|xs|sm|base|lg|\d?xl)|flex|grid|block|inline|row|col|container(-fluid)?|relative|absolute|sticky|fixed|small|lead|\w+:.+)$/;
const own = el => [...el.childNodes].filter(n => n.nodeType === 3 && n.data.trim());
const inside = (a, b) => { for (let e = b; e; e = up(e)) if (e === a) return true; return false; };
const round = r => r.map(v => Math.round(v));
const box = el => { const r = el.getBoundingClientRect(); return [r.left, r.top, r.width, r.height]; };
const onPage = r => [r[0] + root().scrollLeft, r[1] + root().scrollTop, r[2], r[3]];
const union = (a, b) => { const x = Math.min(a[0], b[0]), y = Math.min(a[1], b[1]); return [x, y, Math.max(a[0] + a[2], b[0] + b[2]) - x, Math.max(a[1] + a[3], b[1] + b[3]) - y]; };
const share = (a, b) => { const x = Math.max(a[0], b[0]), y = Math.max(a[1], b[1]); return [x, y, Math.min(a[0] + a[2], b[0] + b[2]) - x, Math.min(a[1] + a[3], b[1] + b[3]) - y]; };
const local = c => { const m = /^_(.+?)_[\w-]{5}(_\d+)?$/.exec(c) || /^[\w-]+?-module__[\w-]+?__([\w-]+)$/.exec(c) || /^[A-Za-z][\w-]*?_([\w-]+?)__(?=[\w-]*[A-Z\d])[\w-]{5}$/.exec(c); return m ? m[1] : c; };  // the name in the file, for CSS modules
const plain = c => c.split(' ').map(local).filter(x => x && !/^(css|sc|svelte|jsx|astro)-|^s-[\w-]{10,}$|[:[\]/]|^_|^\d/.test(x));

// The name a person would use for this element.
function name(el) { const c = plain(cls(el)).slice(0, 2).join('.'); return el.localName + (el.id && !/\d{3}|:/.test(el.id) ? '#' + el.id : c ? '.' + c : ''); }
function says(el) { return words(el.getAttribute('aria-label') || (el.innerText === undefined ? el.textContent : el.innerText) || el.getAttribute('title') || el.getAttribute('alt') || el.getAttribute('placeholder') || (el.localName === 'svg' && (el.querySelector('title') || {}).textContent) || '').slice(0, 60); }
const OFF = ':disabled,[aria-disabled="true"],[data-disabled]:not([data-disabled="false"]),[inert],.disabled,.is-disabled';
const off = el => { for (let e = el; e; e = up(e)) if (e.matches(OFF)) return true; return false; };
const visible = el => { const r = el.getBoundingClientRect(); return r.width > 1 && r.height > 1 && el.checkVisibility({visibilityProperty: true, contentVisibilityAuto: true}); };
const faint = el => { let o = 1; for (let e = el; e; e = up(e)) o *= +css(e).opacity; return o < .1; };
const forEars = el => { for (let e = el, n = 0; e && n < 3; e = up(e), n++) { const s = css(e); if (/rect\((0|1)px[, ]+(0|1)px/.test(s.clip) || /inset\((50|100)%/.test(s.clipPath) || s.overflow !== 'visible' && e.offsetWidth <= 2 && e.offsetHeight <= 2) return true; } return false; };  // text for screen readers only
const about = (el, more) => ({id: id(el), key: path(el), tag: el.localName, name: name(el), cls: cls(el), says: says(el), ...more});
const at = (x, y) => { let e = document.elementFromPoint(x, y); while (e && e.shadowRoot) { const d = e.shadowRoot.elementFromPoint(x, y); if (!d || d === e) break; e = d; } return e; };
const see = s => { const m = /^rgba?\([\d.]+, [\d.]+, [\d.]+(?:, ([\d.]+))?\)$/.exec(s); return m ? (m[1] === undefined ? 1 : +m[1]) : 1; };  // how solid a colour is

// The boxes around an element that can cut it off or slide it. The last value says whether it is fixed to the screen.
function around(el) {
  const out = [], top = document.documentElement, free = css(top).overflowX === 'visible' && css(top).overflowY === 'visible';
  let pos = css(el).position, e = el;
  while ((e = up(e)) && e !== top) {
    const s = css(e), holds = s.transform !== 'none' || s.filter !== 'none' || s.perspective !== 'none' || s.containerType === 'size' || /paint|layout|strict|content/.test(s.contain) || (s.backdropFilter || 'none') !== 'none' || /transform/.test(s.willChange);
    if (pos === 'fixed' && !holds || pos === 'absolute' && s.position === 'static' && !holds) continue;
    pos = s.position;
    if (e === document.body && free) continue;  // the browser takes the overflow of <body> for the whole window
    if (s.overflowX !== 'visible' || s.overflowY !== 'visible') out.push([e, s]);
  }
  return {boxes: out, fixed: pos === 'fixed' || inTop(el)};
}
const inTop = el => { for (let e = el; e; e = up(e)) if (e.matches('dialog:modal,:popover-open')) return true; return false; };
const locked = axis => { const h = css(document.documentElement), b = document.body ? css(document.body) : h, k = 'overflow' + axis; return /hidden|clip/.test(h[k] === 'visible' ? b[k] : h[k]); };

// Can a person bring this box into view? null = yes. Otherwise which side is lost, how much, and what cuts it off.
function lost(el, r, words) {
  words = words && Math.max(5, Math.min(12, parseFloat(css(el).fontSize) / 2));  // half a letter  // `words`: the box is that of its text, so the element itself can cut it off or slide it
  const {boxes, fixed} = around(el);
  if (words && el !== document.body) { const s = css(el); if (s.overflowX !== 'visible' || s.overflowY !== 'visible') boxes.unshift([el, s]); }
  let left = 0, right = 0, upward = 0, down = 0;  // how far scrolling can move it
  for (const [e, s] of boxes) {
    const b = e.getBoundingClientRect(), c = [b.left + e.clientLeft, b.top + e.clientTop, e.clientWidth, e.clientHeight];
    const x = /auto|scroll/.test(s.overflowX), y = /auto|scroll/.test(s.overflowY);
    if (x) { left += e.scrollWidth - e.clientWidth - e.scrollLeft; right += e.scrollLeft; }
    if (y) { upward += e.scrollHeight - e.clientHeight - e.scrollTop; down += e.scrollTop; }
    const miss = beyond(r, words, c, x ? [1e6, 1e6] : [left, right], y ? [1e6, 1e6] : [upward, down], !/visible/.test(s.overflowX), !/visible/.test(s.overflowY));
    if (miss) return {...miss, by: id(e), name: name(e)};
  }
  const slides = !fixed && !locked('X') && root().scrollWidth > W() + 1, rolls = !fixed && !locked('Y');
  const t = root(), miss = beyond(r, words, [0, 0, W(), H()], slides ? [1e6, right] : [left, right], rolls ? [1e6, down + t.scrollTop] : [upward, down], true, true);
  return miss ? {...miss, by: null, name: fixed ? 'the screen' : 'the edge of the screen', fixed} : null;
}
function beyond(r, words, c, [l, ri], [u, d], cutsX, cutsY) {
  const out = [];
  if (cutsX) {
    if (r[0] + r[2] - l > c[0] + c[2]) out.push(['right', r[0] + r[2] - l - c[0] - c[2], r[2]]);
    if (r[0] + ri < c[0]) out.push(['left', c[0] - r[0] - ri, r[2]]);
  }
  if (cutsY) {
    if (r[1] + r[3] - u > c[1] + c[3]) out.push(['bottom', r[1] + r[3] - u - c[1] - c[3], r[3]]);
    if (r[1] + d < c[1]) out.push(['top', c[1] - r[1] - d, r[3]]);
  }
  const bad = out.filter(o => o[1] > (words && /left|right/.test(o[0]) ? words : Math.max(4, Math.min(24, o[2] * .2)))).sort((a, b) => b[1] - a[1])[0];
  return bad ? {side: bad[0], px: Math.round(bad[1]), all: bad[1] >= bad[2] - 1} : null;
}

// Where it is painted: its box without what the boxes around it cut away.
function painted(el, r) {
  r = r || box(el);
  for (const [e] of around(el).boxes) { const b = e.getBoundingClientRect(); r = share(r, [b.left, b.top, b.width, b.height]); }
  return r;
}
const shown = el => { if (!visible(el) || faint(el)) return false; const r = painted(el); return r[2] > 2 && r[3] > 2; };

// ---------------------------------------------------------------- what can be tapped
const TAP = 'a[href],button,input:not([type=hidden]),select,textarea,summary,[role=button],[role=link],[role=checkbox],[role=radio],[role=switch],[role=tab],[role=menuitem],[role=menuitemradio],[role=menuitemcheckbox],[role=option],[role=combobox],[onclick],[contenteditable=""],[contenteditable=true]';
const props = el => { const k = Object.keys(el).find(k => k.startsWith('__reactProps$')); return k ? el[k] || {} : {}; };
function tappable(from) {
  const out = [];
  for (const top of from || [document.body]) for (const el of walk(top)) {
    if (!el.matches(TAP) && !(props(el).onClick && css(el).cursor === 'pointer') && !(css(el).cursor === 'pointer' && el.localName !== 'label' && up(el) && css(up(el)).cursor !== 'pointer' && !el.querySelector(TAP) && !el.closest(TAP) && !el.closest('label'))) continue;
    if (!visible(el) && !(el.labels && [...el.labels].some(visible)) || off(el)) continue;
    if (el.localName === 'input' && /^(range|color)$/.test(el.type)) continue;
    if (el.closest('svg') && el.localName !== 'svg') continue;
    out.push(el);
  }
  return out;
}
const iconBox = p => { const s = css(p), b = box(p); return b[2] < 72 && b[3] < 72 && kids(p).length === 1 && kids(p)[0].matches('img,svg') && !words(p.textContent) && (see(s.backgroundColor) > .5 || s.borderTopWidth !== '0px' || s.cursor === 'pointer'); };  // a picture in a little box: most likely a button
const isLink = el => el.localName === 'a' && el.hasAttribute('href');
const inText = el => {  // a link in the middle of a sentence cannot be larger than the line
  if (!/^inline$/.test(css(el).display)) return false;
  let p = up(el); while (p && css(p).display === 'inline') p = up(p);
  if (!p) return false;
  let mine = 0; for (const a of p.querySelectorAll('a,button')) mine += words(a.textContent).length;
  return words(p.textContent).length - mine >= 12;
};
// How much of the screen really belongs to this thing: its own box, an ::after that makes it larger, its label.
function area(el) {
  const rs = [...el.getClientRects()].sort((a, b) => b.width * b.height - a.width * a.height), labels = el.labels ? [...el.labels] : [];
  let r = rs.length ? [rs[0].left, rs[0].top, rs[0].width, rs[0].height] : box(el);
  const mine = e => !!e && (e === el || inside(el, e) || labels.some(l => l === e || inside(l, e)) || (e.localName === 'label' && e.control === el));
  if (r[2] < 2 || r[3] < 2 || faint(el)) { const l = labels.find(visible); if (!l) return null; r = box(l); }
  const cx = Math.min(W() - 1, Math.max(0, r[0] + r[2] / 2)), cy = r[1] + r[3] / 2, hit = at(cx, cy);
  if (!mine(hit)) return {r, under: hit};
  const go = (dx, dy, most) => { let n = 0; while (n < most && mine(at(cx + dx * (n + 1), cy + dy * (n + 1)))) n += 1; return n; };
  const l = go(-1, 0, 60), ri = go(1, 0, 60), u = go(0, -1, 40), d = go(0, 1, 40);
  let a = [cx - l, cy - u, l + ri + 1, u + d + 1];
  for (const b of labels) if (visible(b)) a = union(a, box(b));
  return {r, a};
}
const scrolled = () => { const t = []; for (const e of [root(), ...document.querySelectorAll('*')]) if (e.scrollTop || e.scrollLeft || e === root()) t.push([e, e.scrollLeft, e.scrollTop]); return t; };
const back = t => { const on = new Set(t.map(x => x[0])); for (const e of document.querySelectorAll('*')) if (!on.has(e) && (e.scrollTop || e.scrollLeft)) { e.scrollTo({left: 0, top: 0, behavior: 'instant'}); } for (const [e, x, y] of t) e.scrollTo({left: x, top: y, behavior: 'instant'}); };

function targets(from) {
  const all = [], keep = scrolled();
  for (const el of tappable(from)) {
    if (forEars(el) || faint(el) && !(el.labels && el.labels.length)) continue;
    const b = box(el), at0 = onPage(b);
    if (!from && !around(el).fixed && painted(el)[2] < 2 && !around(el).boxes.some(([, s]) => /auto|scroll/.test(s.overflowX + s.overflowY))) continue;  // slid away
    all.push({el, r: at0, small: b[2] < 44 || b[3] < 44});
  }
  for (const t of all) if (t.small) {
    const b = t.el.getBoundingClientRect();
    if (b.top < 60 || b.bottom > H() - 60 || b.left < 0 || b.right > W()) t.el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'});
    const a = area(t.el);
    if (!a) { t.skip = true; continue; }
    if (a.under !== undefined) { t.under = a.under; continue; }
    t.a = onPage(a.a);
  }
  back(keep);
  const out = [];
  for (const t of all) {
    if (!t.small || t.skip || !t.a) continue;
    const [w, h] = [t.a[2], t.a[3]];
    if (t.r[0] < -2 || t.r[0] + t.r[2] > W() + 2) continue;  // it is cut off, and that is said already
    if (w >= 44 && h >= 44) continue;
    const cx = t.a[0] + w / 2, cy = t.a[1] + h / 2, control = !isLink(t.el) || !!t.el.querySelector('svg,img') && !words(t.el.textContent);
    let near = null, best = 1e9;
    for (const o of all) {
      if (o === t || o.skip || inside(o.el, t.el) || inside(t.el, o.el)) continue;
      const r = o.a || o.r, dx = Math.max(r[0] - cx, 0, cx - r[0] - r[2]), dy = Math.max(r[1] - cy, 0, cy - r[1] - r[3]);
      let far = Math.hypot(dx, dy);  // from the middle of this one to the edge of that one
      if (o.a && (o.a[2] < 24 || o.a[3] < 24)) far = Math.min(far, Math.hypot(o.a[0] + o.a[2] / 2 - cx, o.a[1] + o.a[3] / 2 - cy) - 12);
      if (far < best) { best = far; near = o; }
    }
    const tight = (w < 24 || h < 24) && best < 12;  // WCAG 2.5.8: 24 px, or as much room around it
    out.push(about(t.el, {rect: round(t.r), size: [Math.round(w), Math.round(h)], tight, tiny: control && (w < 30 && h < 30 || w < 16), flat: css(t.el).display === 'inline', inline: inText(t.el), icon: !words(t.el.textContent), near: tight && near ? says(near.el) || name(near.el) : '', type: t.el.type || '', home: (() => { for (let p = up(t.el); p && p !== document.body; p = up(p)) { const own = cls(p).split(' ').find(c => c && !COMMON.test(c)); if (own || p.matches('nav,header,footer,aside,form,ul,ol,table')) return own || p.localName; } let p = up(t.el); while (p && p !== document.body && !cls(p)) p = up(p); return p && p !== document.body ? cls(p) : ''; })(), group: (() => { const p = up(t.el) && up(t.el).closest('nav,header,footer,aside,form,ul,ol,table,dialog,[role=dialog],[role=navigation]'); return p ? name(p) + cls(p) : ''; })(), named: !!(el => el.labels && el.labels.length)(t.el)}));
  }
  return {small: out.filter(t => !t.inline), count: all.length};
}

// ---------------------------------------------------------------- fields that make an iPhone zoom in
function fields(from) {
  const out = [];
  for (const top of from || [document.body]) for (const el of walk(top)) {
    if (!el.matches('input,select,textarea,[contenteditable=""],[contenteditable=true]') || /^(hidden|checkbox|radio|range|color|file|button|submit|reset|image)$/.test(el.type || '') && el.localName === 'input') continue;
    if (!visible(el) || faint(el) || off(el) || el.readOnly) continue;
    const s = parseFloat(css(el).fontSize);
    if (s < 15.9) out.push(about(el, {rect: round(onPage(box(el))), px: Math.round(s * 10) / 10, says: el.getAttribute('aria-label') || el.placeholder || (el.labels && el.labels[0] && words(el.labels[0].innerText)) || el.name || ''}));
  }
  return out;
}

// ---------------------------------------------------------------- words: cut off, squeezed, on top of each other
const range = document.createRange();
function texts(from) {
  const out = [];
  for (const top of from || [document.body]) for (const el of walk(top)) {
    if (/^(SELECT|TEXTAREA|IFRAME|CANVAS)$/.test(el.tagName) || el.localName === 'svg') continue;
    const nodes = own(el);
    if (!nodes.length || !visible(el) || faint(el) || forEars(el)) continue;
    const rects = nodes.slice(0, 8).flatMap(n => { range.selectNodeContents(n); return [...range.getClientRects()]; }).filter(r => r.width > 1 && r.height > 1);
    if (!rects.length) continue;
    const lines = [];
    for (const r of rects) { const l = lines.find(l => Math.abs(l[1] + l[3] / 2 - r.top - r.height / 2) < r.height / 2); if (l) { const u = union(l, [r.left, r.top, r.width, r.height]); l.splice(0, 4, ...u); } else lines.push([r.left, r.top, r.width, r.height]); }
    let all = lines[0]; for (const l of lines) all = union(all, l);
    out.push({el, lines, r: all, chars: words(nodes.map(n => n.data).join(' ')).length});
  }
  return out;
}
const short = (el, by) => { for (let e = el, n = 0; e && n < 4; e = up(e), n++) { const s = css(e); if (s.textOverflow === 'ellipsis' && s.overflowX !== 'visible' || s.webkitLineClamp !== 'none') return true; if (e === by) break; } return false; };  // shortened on purpose
const LIST = /carousel|slider|slides?\b|swiper|marquee|ticker|splide|glide|embla|keen/i;
function carousel(by, el) {  // a row of slides that a script moves
  for (let e = el, n = 0; e && n < 7; e = up(e), n++) {
    if (LIST.test(cls(e) + ' ' + (e.getAttribute('aria-roledescription') || ''))) return true;
    const s = css(e); if (s.animationName !== 'none' && s.animationIterationCount === 'infinite' || s.transform !== 'none' && away(e, s, by)) return true;
    if (e === by) break;
  }
  return false;
}
function away(e, s, by) {  // turned, or moved so far that most of it is outside: that is how things wait for their turn
  const m = new DOMMatrix(s.transform); if (!m.is2D || Math.abs(m.b) > .03 || Math.abs(m.c) > .03) return true;
  const r = box(e), b = by ? box(by) : [0, 0, W(), H()], x = Math.min(r[0] + r[2], b[0] + b[2]) - Math.max(r[0], b[0]), y = Math.min(r[1] + r[3], b[1] + b[3]) - Math.max(r[1], b[1]);
  return x < r[2] * .5 && x < b[2] * .5 || by && y < Math.min(r[3], b[3]) * .5;
}
const crosses = el => { for (let e = up(el), n = 0; e && e !== document.body && n < 4; e = up(e), n++) { const r = box(e); if (r[1] < H() - 4 && r[1] + r[3] > H()) return true; if (r[3] > H() * .25) return false; } return false; };  // the box it stands in begins on the screen
function cutOff(list, from) {
  const out = [];
  for (const t of list) {
    const m = lost(t.el, t.r, !t.control);
    if (!m) continue;
    const by = m.by === null ? null : O.els[m.by];
    if (by && short(t.el, by) || carousel(by, t.el) || t.el.closest('[aria-hidden=true]')) continue;
    const pane = m.all && /right|bottom/.test(m.side) && !m.fixed && !aside(t.el) && !from && (by ? box(by)[2] >= W() * .9 && box(by)[3] >= H() * .5 : m.side === 'bottom' && !crosses(t.el));  // a whole column that nobody can get to. Whoever asks has to know whether a computer shows it
    if (m.all && !pane && (by || m.side !== 'right' || m.fixed || aside(t.el))) if (!(from && m.fixed) && !(!by && m.side === 'bottom' && !m.fixed && !aside(t.el) && crosses(t.el))) continue;  // it is somewhere else on purpose: a drawer that is closed, a slide
    if (by && /top|bottom/.test(m.side) && [...(up(by) || by).querySelectorAll('button,a')].some(b => !inside(by, b) && /more|expand|all|展开|更多|全部/i.test(says(b)))) continue;
    let row = up(t.el); while (row && row !== document.body && kids(row).length < 2) row = up(row);
    out.push(about(t.el, {rect: round(onPage(t.r)), side: m.side, px: m.px, all: m.all, by: m.name, byId: m.by, fixed: !!m.fixed, control: !!t.control, says: says(t.el), pane, row: row ? cls(row) || name(row) + path(row) : ''}));
  }
  return out.filter(t => !out.some(o => o !== t && o.side === t.side && (o.id === t.id ? o.control && !t.control : inside(O.els[o.id], O.els[t.id]))));
}
const aside = el => { for (let e = el; e && e !== document.body; e = up(e)) { const s = css(e); if (/fixed|absolute/.test(s.position) || s.transform !== 'none') { const r = box(e); if (r[0] >= W() - 4 || r[1] >= H() - 4 || r[0] + r[2] <= 4 || r[1] + r[3] <= 4) return true; } } return false; };  // it stands in something that waits outside of the screen
function squeezed(list) {
  const out = [];
  for (const t of list) {
    const n = t.lines.length, cjk = /[\u3040-\u9fff\uac00-\ud7af]/.test(t.el.textContent), s = css(t.el);
    if (n < 4 || t.chars < (cjk ? 6 : 14) || t.chars / n > (cjk ? 3.2 : 7.5) || s.writingMode !== 'horizontal-tb') continue;
    if (t.r[2] > W() * .34 || t.el.querySelector('br') || t.el.localName === 'pre') continue;
    out.push(about(t.el, {rect: round(onPage(t.r)), lines: n, wide: Math.round(t.r[2]), chars: t.chars, fix: unsqueeze(t.el, n)}));
  }
  return out;
}
const linesOf = el => { const t = texts([el]).find(t => t.el === el); return t ? t.lines.length : 0; };
function unsqueeze(el, n) {
  for (let e = up(el), k = 0; e && e !== document.body && k < 6; e = up(e), k++) {
    const s = css(e), tries = /flex/.test(s.display) && /^row/.test(s.flexDirection) && kids(e).length > 1 ? [['flex-wrap', 'wrap'], ['flex-direction', 'column']] : /grid/.test(s.display) && s.gridTemplateColumns.split(' ').length > 1 ? [['grid-template-columns', 'minmax(0, 1fr)']] : e.localName === 'tr' ? [] : s.columnCount !== 'auto' && +s.columnCount > 1 ? [['column-count', '1']] : [];
    for (const [p, v] of tries) if (trying([[e, {[p]: v}]], () => linesOf(el)) <= Math.max(2, n / 2)) return {on: id(e), name: name(e), prop: p, value: v};
    if (e.localName === 'table') return {on: id(e), name: name(e), prop: 'table', value: ''};
  }
  return null;
}
const lies = (el, other) => { let got = null; for (let e = el; e && e !== document.body && !inside(e, other); e = up(e)) if (/absolute|fixed/.test(css(e).position)) got = e; return got; };
function overlaps(list, controls) {
  const out = [], some = [];
  const moves = el => { for (let e = el; e; e = up(e)) if (/fixed|sticky/.test(css(e).position)) return true; return false; };
  for (const t of list) for (const l of t.lines.slice(0, 12)) { const r = painted(t.el, [l[0], l[1] + l[3] * .18, l[2], l[3] * .64]); if (r[2] > 4 && r[3] > 4) some.push({el: t.el, r, text: true}); }
  for (const el of controls) { const r = painted(el); if (r[2] > 4 && r[3] > 4 && !isLink(el)) some.push({el, r}); }
  some.sort((a, b) => a.r[1] - b.r[1]);
  const seen = new Set(), lids = new Set();
  const floats = [...new Set(list.map(t => { let e = t.el; while (e && e !== document.body && !(css(e).position === 'absolute' && see(css(e).backgroundColor) > .8)) e = up(e); return e; }))].filter(e => e && e !== document.body && !moves(e));
  for (const lid of floats) {  // a window or a menu that lies on the words of the page
    const r = painted(lid), under = r[2] < 60 || r[3] < 40 || r[2] > W() * .9 && r[3] > H() * .6 ? [] : list.filter(t => { const x = t.r[0] + t.r[2] / 2, y = t.r[1] + t.r[3] / 2; return x > r[0] && x < r[0] + r[2] && y > r[1] && y < r[1] + r[3] && !inside(lid, t.el) && !t.el.closest('[aria-hidden=true]') && !carousel(null, t.el); });
    if (!under.length) continue;
    const keep = scrolled(), hid = under.filter(t => { t.el.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'}); range.selectNodeContents(t.el); const b = range.getBoundingClientRect(), h = at(b.left + b.width / 2, b.top + b.height / 2); return h && inside(lid, h); });
    back(keep);
    if (hid.length) lids.add(lid);
    for (const t of hid.slice(0, 6)) out.push(about(lid, {rect: round(onPage(r)), other: about(t.el, {}), lid: about(lid, {}), solid: true, px: Math.round(t.r[2]), py: Math.round(t.r[3])}));
  }
  for (let i = 0; i < some.length && out.length < 12; i++) for (let j = i + 1; j < some.length && some[j].r[1] < some[i].r[1] + some[i].r[3]; j++) {
    const a = some[i], b = some[j], s = share(a.r, b.r);
    if (s[2] < 6 || s[3] < 6 || a.el === b.el || inside(a.el, b.el) || inside(b.el, a.el) || !a.text && !b.text && false) continue;
    const sa = a.r[2] * a.r[3], sb = b.r[2] * b.r[3], sh = s[2] * s[3];
    if (sh < Math.min(sa, sb) * .2) continue;
    if (!(a.text && b.text) && sh > Math.min(sa, sb) * .88) continue;  // a hint, an icon or a count that sits inside of a field or a button
    const k = id(a.el) + ':' + id(b.el);
    if (seen.has(k) || moves(a.el) || moves(b.el) || says(a.el) === says(b.el) || a.el.closest('[aria-hidden=true]') || b.el.closest('[aria-hidden=true]') || carousel(null, a.el) || a.el.closest('label') && a.el.closest('label') === b.el.closest('label')) continue;
    const lab = (x, y) => x.el.localName === 'label' && (x.el.control === y.el || y.el.localName === 'input');
    if (lab(a, b) || lab(b, a)) continue;
    seen.add(k);
    // one of them may stand in a box that floats: then this box is what lies on everything else
    if ([...lids].some(l => inside(l, a.el) !== inside(l, b.el))) continue;
    const top = lies(a.el, b.el) ? [a, b] : lies(b.el, a.el) ? [b, a] : null, [x, y] = top || [a, b], lid = top && lies(x.el, y.el);
    out.push(about(x.el, {rect: round(onPage(lid ? painted(lid) : union(a.r, b.r))), other: about(y.el, {}), lid: lid ? about(lid, {}) : null, px: Math.round(s[2]), py: Math.round(s[3])}));
  }
  return out;
}

// ---------------------------------------------------------------- something that lies in front and never goes away
function covered(end) {  // at the very top, or at the very end of the page
  const out = [], keep = scrolled(), places = [root(), ...big().filter(e => e !== root())];
  for (const s of places) {
    s.scrollTo({top: end ? 1e7 : 0, behavior: 'instant'});
    if (end && s.scrollTop < 8 && s === root() && places.length > 1) continue;
    const list = [...texts(s === root() ? null : [s]).map(t => ({el: t.el, r: t.r, text: 1})), ...tappable(s === root() ? null : [s]).map(el => ({el, r: box(el)}))];
    const hits = new Map();
    for (const t of list) {
      const cy = t.r[1] + t.r[3] / 2, cx = Math.min(W() - 2, Math.max(2, t.r[0] + Math.min(t.r[2], W()) / 2));
      if (cy < 0 || cy > H() || (end ? cy < H() * .5 : cy > H() * .5) || forEars(t.el) || faint(t.el)) continue;
      const q = painted(t.el, t.r); if (cy < q[1] || cy > q[1] + q[3]) continue;  // it waits further down in a box that scrolls
      const h = at(cx, cy);
      if (!h || inside(t.el, h) || inside(h, t.el) || (t.el.labels && [...t.el.labels].some(l => inside(l, h))) || h.localName === 'label' && h.control === t.el) continue;
      let bar = null; for (let e = h; e; e = up(e)) { if (inside(e, t.el)) break; if (/fixed|absolute|sticky/.test(css(e).position)) bar = e; }
      if (!bar || !/fixed|absolute|sticky/.test(css(bar).position) || css(bar).position === 'absolute' && (s === root() || inside(s, bar.offsetParent || bar)) || lost(t.el, t.r, t.text)) continue;
      const b = box(bar);
      if (b[3] > H() * .6 || see(css(bar).backgroundColor) < .5 && !h.matches('img,svg,button,a') && !own(h).length && see(css(h).backgroundColor) < .5) continue;
      const wide = b[2] > W() * .5;
      if (!wide && t.text) continue;  // a round button in the corner may hide some words, but not another button
      if (!hits.has(bar)) hits.set(bar, {t, wide, b, n: 0});
      const x = hits.get(bar); x.n += 1; if (!t.text && x.t.text) x.t = t;
    }
    for (const [bar, x] of hits) out.push(about(x.t.el, {rect: round(onPage(box(x.t.el))), end, bar: about(bar, {}), wide: x.wide, tall: Math.round(x.b[3]), n: x.n, inner: s === root() ? null : id(s), says: says(x.t.el)}));
  }
  back(keep);
  return out;
}
function buried(from) {  // buttons in a window that has just opened, with something else on top of them
  const hits = new Map();
  for (const el of tappable(from)) {
    const r = box(el), x = r[0] + r[2] / 2, y = r[1] + r[3] / 2;
    if (faint(el) || x < 1 || y < 1 || x > W() - 1 || y > H() - 1) continue;
    const h = at(x, y);
    if (!h || inside(el, h) || inside(h, el) || from.some(f => inside(f, h)) || (el.labels && [...el.labels].some(l => inside(l, h)))) continue;
    let bar = null; for (let e = h; e; e = up(e)) if (/fixed|absolute|sticky/.test(css(e).position)) bar = e;
    if (!bar || lost(el, r)) continue;
    if (hits.has(bar)) hits.get(bar).n += 1; else hits.set(bar, {el, n: 1});
  }
  return [...hits].map(([bar, x]) => about(x.el, {rect: round(onPage(box(x.el))), pop: true, end: false, bar: about(bar, {}), wide: true, tall: Math.round(box(bar)[3]), n: x.n, inner: null}));
}
const big = () => { const out = []; for (const e of document.querySelectorAll('body,body *')) { const s = css(e); if (/auto|scroll/.test(s.overflowY) && e.clientHeight > H() * .5 && e.clientWidth > W() * .8 && visible(e) && !e.matches('textarea,pre,table') && !(e === document.body && css(document.documentElement).overflowY === 'visible')) out.push(e); } return out; };

// ---------------------------------------------------------------- the page slides sideways: what makes it so wide?
function trying(changes, f) {
  const was = changes.map(([e]) => [e, e.getAttribute('style')]);
  for (const [e, c] of changes) for (const k in c) e.style.setProperty(k, c[k], 'important');
  try { return f(); } finally { for (const [e, s] of was.reverse()) s === null ? e.removeAttribute('style') : e.setAttribute('style', s); }
}
const NONE = {display: 'none'};
const ends = e => { let m = e.getBoundingClientRect().right; if (own(e).length) { range.selectNodeContents(e); m = Math.max(m, range.getBoundingClientRect().right); } return m; };  // with the words that stick out of it
function reaches(el, edge) { for (const e of walk(el)) if (e.getBoundingClientRect().width > 0 && ends(e) > edge + 1) return true; return false; }
O.wide = (which, shut) => {
  const s = which == null ? root() : O.els[which], extra = () => s.scrollWidth - s.clientWidth, edge = s === root() ? W() : s.getBoundingClientRect().left + s.clientLeft + s.clientWidth;
  s.scrollLeft = 0;
  const out = [], hide = [], tidy = [];
  const start = extra();
  if (start < 2 || s === root() && locked('X') && !shut) return {extra: 0, causes: []};  // cut off there, so nothing slides
  for (let n = 0; n < 8 && extra() > 1; n++) {
    let cur = s === root() ? document.body : s, all = extra();
    for (let depth = 0; depth < 60; depth++) {
      const K = kids(cur).filter(k => !SKIP.has(k.tagName) && css(k).display !== 'none' && css(k).position !== 'fixed' && reaches(k, edge));
      if (!K.length || /^(table|pre|select|video|iframe|svg|canvas|img)$/i.test(cur.localName)) break;
      if (cur !== document.body && (trying(K.map(k => [k, NONE]), extra) > trying([[cur, NONE]], extra) + 1 || trying([...kids(cur), ...kids(up(cur) || cur).filter(k => k !== cur)].map(k => [k, NONE]), () => cur.getBoundingClientRect().right) > edge + 1) && trying([[cur, NONE]], extra) < all) break;  // wide by itself, whatever is in it
      let best = null, most = 1;
      const all_ = kids(cur).filter(k => !SKIP.has(k.tagName));
      for (const k of K) { const alone = trying(all_.filter(o => o !== k).map(o => [o, NONE]), extra); if (alone > most) { most = alone; best = k; } }
      if (!best) break;  // only together they are too wide
      cur = best;
    }
    if (cur === document.body || cur === s) { out.push(reason(cur, extra, all, edge)); break; }
    const twins = kids(up(cur) || cur).filter(k => k !== cur && k.localName === cur.localName && cls(k) === cls(cur) && reaches(k, edge));
    const others = [...document.querySelectorAll(cur.localName)].filter(k => k !== cur && cls(k) === cls(cur) && !twins.includes(k) && cls(cur) && reaches(k, edge));
    const group = [cur, ...twins, ...others], c = reason(cur, extra, all, edge, group);
    c.count = group.length;
    out.push(c);
    for (const e of group) { tidy.push([e, e.getAttribute('style')]); e.style.setProperty('display', 'none', 'important'); }
    if (extra() >= all && n > 2) break;
  }
  for (const [e, st] of tidy.reverse()) st === null ? e.removeAttribute('style') : e.setAttribute('style', st);
  return {extra: Math.round(start), causes: out};
};
function reason(el, extra, all, edge, group = [el]) {
  const s = css(el), r = el.getBoundingClientRect(), tag = el.localName, p = up(el), ps = p && css(p), tries = [];
  const base = trying([...group.map(e => [e, NONE])], extra);  // what is left without it: other things may be too wide as well
  const row = /flex/.test(s.display) && /^row/.test(s.flexDirection) && s.flexWrap === 'nowrap', grid = /grid/.test(s.display), text = own(el).length > 0 && trying(group.map(e => [e, {'font-size': '0', 'letter-spacing': '0'}]), () => extra() < all - 1 && el.getBoundingClientRect().right <= edge + 1);  // is it the words, or the box around them?
  let kind = 'box';
  const fits = () => extra() <= base + 1, items = []; for (let e = el; e && e !== document.body; e = up(e)) { const q = up(e) && css(up(e)).display; if (/flex|grid/.test(q || '') && css(e).minWidth === 'auto') items.push(e); }  // a child of a flex row or a grid does not get smaller than its content, unless it is told so
  const wider = row && [null, ...items].some(i => trying([...group.map(e => [e, {'max-width': '100%'}]), ...(i ? [[i, {'min-width': '0'}]] : [])], fits));  // not what is in it, but its own width
  if (tag === 'table') { kind = 'table'; tries.push(['parent', {'overflow-x': 'auto'}]); }
  else if (tag === 'pre' || tag === 'code' && ps && p.localName === 'pre' || /pre$/.test(s.whiteSpace) && text) { kind = 'code'; tries.push(['self', {'overflow-x': 'auto', 'max-width': '100%'}]); }
  else if (/^(img|video|iframe|canvas|svg|embed|object|picture)$/.test(tag)) { kind = 'media'; tries.push(['self', {'max-width': '100%'}], ['self', {'width': '100%', 'min-width': '0'}]); }
  else if (/absolute|relative/.test(s.position) && (r.left >= edge - 1 || s.position === 'absolute')) { kind = 'placed'; tries.push(['parent', {'overflow-x': 'clip'}], ['self', {'max-width': '100%', 'right': '0', 'left': 'auto'}]); }
  else if (row && !wider && kids(el).length > 1 && !(el.style.width || '').includes('px')) { kind = 'row'; tries.push(['self', {'flex-wrap': 'wrap'}], ['self', {'flex-wrap': 'wrap', 'min-width': '0', 'max-width': '100%'}], ['self', {'overflow-x': 'auto'}]); }
  else if (grid && kids(el).length > 0) { kind = 'grid'; tries.push(['self', {'grid-template-columns': 'repeat(auto-fit, minmax(min(100%, 240px), 1fr))'}], ['self', {'grid-template-columns': 'minmax(0, 1fr)'}]); }
  else if (text && /nowrap/.test(s.whiteSpace)) { kind = 'nowrap'; if (s.textOverflow !== 'ellipsis') tries.push(['self', {'white-space': 'normal'}], ['self', {'white-space': 'normal', 'overflow-wrap': 'anywhere'}]); }
  else if (text) { kind = 'word'; const px = parseFloat(s.fontSize); if (px >= 40) { range.selectNodeContents(el); tries.push(['self', {'font-size': `min(${Math.round(px)}px, ${Math.floor(px / range.getBoundingClientRect().width * 94)}vw)`}]); } tries.push(['self', {'overflow-wrap': 'anywhere'}], ['self', {'overflow-wrap': 'anywhere', 'min-width': '0'}]); }
  tries.push(['self', {'max-width': '100%'}], ['self', {'max-width': '100%', 'min-width': '0'}], ['self', {'width': 'auto', 'min-width': '0', 'max-width': '100%', 'margin-left': '0', 'margin-right': '0'}], ['self', {'box-sizing': 'border-box'}]);
  let fix = null;
  if (kind === 'row') for (const k of kids(el)) if (!fix && k.getBoundingClientRect().width > W() * .5 && css(k).minWidth === 'auto' && trying([[k, {'min-width': '0'}]], fits)) fix = {on: id(k), name: name(k), css: {'min-width': '0'}};  // the column with the page in it
  if (kind === 'nowrap' && s.textOverflow === 'ellipsis' || kind !== 'row') for (const it of items) if (trying([[it, {'min-width': '0'}]], fits)) { fix = {on: id(it), name: name(it), css: {'min-width': '0'}}; break; }
  const styles = where => c => where === 'parent' && p && p !== document.body ? [[p, c]] : group.map(e => [e, c]);
  if (!fix || /table|code/.test(kind)) for (const [where, c] of tries) {
    const change = styles(where)(c);
    if (where === 'parent' && (!p || p === document.body || kids(p).length > 1 && kind === 'table')) { if (kind === 'table') { const it = items.find(i => trying([[el, {display: 'block', 'overflow-x': 'auto'}], [i, {'min-width': '0'}]], fits)); fix = {on: id(el), name: name(el), css: {wrap: 'overflow-x: auto'}, ok: trying([[el, {display: 'block', 'overflow-x': 'auto', 'max-width': '100%'}]], fits) || !!it, also: !trying([[el, {display: 'block', 'overflow-x': 'auto', 'max-width': '100%'}]], fits) && it ? {on: id(it), name: name(it)} : undefined}; } break; }
    if (trying(change, fits)) { fix = {on: id(change[0][0]), name: name(change[0][0]), css: c}; break; }
    const it = items.find(i => trying([...change, [i, {'min-width': '0'}]], fits));
    if (it) { fix = {on: id(change[0][0]), name: name(change[0][0]), css: c, also: {on: id(it), name: name(it)}}; break; }
  }
  const spread = /^(placed)$/.test(kind) && !words(el.textContent) && !el.querySelector(TAP) && !iconBox(el);
  return about(el, {why: kind, rect: round(onPage(box(el))), over: Math.round(Math.max(...[...walk(el)].slice(0, 400).map(ends)) - edge), n: kids(el).length, fix, decor: spread, item: items.length ? id(items[0]) : null, long: kind === 'word' ? words(el.textContent).split(' ').sort((a, b) => b.length - a.length)[0].slice(0, 50) : ''});
}
function healed(causes, cut) {  // what is not cut off any more when these causes are mended
  const all = [];
  for (const {id: i, fix} of causes) {
    if (!fix || fix.css.wrap) continue;
    const el = O.els[fix.on], twins = fix.on === i && cls(el) ? [...document.querySelectorAll(el.localName)].filter(k => cls(k) === cls(el)) : [el];
    for (const e of twins) all.push([e, fix.css]);
    if (fix.also) all.push([O.els[fix.also.on], {'min-width': '0'}]);
  }
  return all.length ? trying(all, () => cut.filter(t => !lost(O.els[t.id], box(O.els[t.id]), !t.control))) : [];
}
// A part of the page that scrolls down by itself also slides sideways when something in it is too wide.
O.lanes = () => big().filter(e => { const s = css(e); if (e.scrollWidth <= e.clientWidth + 1 || e.scrollHeight <= e.clientHeight + 1 && e.clientWidth < W() - 2 || !/auto|scroll/.test(s.overflowX)) return false; return !meantX(e); }).map(id);
function meantX(el) { if (/overflow-x\s*:\s*(auto|scroll)/.test(el.getAttribute('style') || '') || /(^|\s)overflow-x-(auto|scroll)(\s|$)/.test(cls(el))) return true; for (const [r, sel] of rules()) if (/overflow-x\s*:\s*(auto|scroll)/.test(r.style.cssText)) try { if (el.matches(sel)) return true; } catch (e) {} return false; }

// ---------------------------------------------------------------- the style sheets
function* rules() {  // [rule, whole selector, the conditions around it]
  function* go(list, conds, outer, depth) {
    if (depth > 12) return;
    for (const r of list || []) {
      let sel = outer, c = conds;
      if (r.selectorText) sel = outer ? r.selectorText.split(',').map(s => s.includes('&') ? s.replace(/&/g, `:is(${outer})`) : `:is(${outer}) ${s}`).join(',') : r.selectorText;
      if (r instanceof CSSMediaRule) c = [...conds, r.media.mediaText];
      if (r.style && sel) yield [r, sel, c];
      if (r.cssRules && r.cssRules.length) yield* go(r.cssRules, c, sel, depth + 1);
      if (r.styleSheet) { let l; try { l = r.styleSheet.cssRules; } catch (e) { continue; } yield* go(l, r.media && r.media.mediaText ? [...c, r.media.mediaText] : c, '', depth + 1); }
    }
  }
  for (const s of [...document.styleSheets, ...document.adoptedStyleSheets]) { if (s === sheet || s.disabled) continue; let l; try { l = s.cssRules; } catch (e) { continue; } yield* go(l, s.media && s.media.mediaText ? [s.media.mediaText] : [], '', 0); }
}

// Safari and Chrome on a phone: 100vh is the height without the bars of the browser, but at first the bars are there.
const VH = /(?<![\w.])(-?\d*\.?\d+)l?vh\b/g, saved = new Map();
O.bars = tall => {
  O.unbars();
  for (const [r, sel] of rules()) { const t = r.style.cssText; if (t.search(VH) >= 0) { saved.set(r, [t, sel]); r.style.cssText = t.replace(VH, (m, n) => n * tall / 100 + 'px'); } }
  for (const e of document.querySelectorAll('[style*=vh]')) { const t = e.getAttribute('style'); if (t.search(VH) >= 0) { saved.set(e, [t, null]); e.setAttribute('style', t.replace(VH, (m, n) => n * tall / 100 + 'px')); } }
  return saved.size;
};
O.unbars = () => { for (const [r, [t, sel]] of saved) if (sel === null) r.setAttribute('style', t); else r.style.cssText = t; saved.clear(); return 1; };
function tallRule(el) {  // the nearest box around it whose height is written in vh
  for (let e = el; e; e = up(e)) for (const [r, [t, sel]] of saved) {
    const m = /(?:^|;)\s*((?:min-|max-)?height|top|inset|grid-template-rows|--[\w-]+)\s*:\s*([^;]*\dl?vh[^;]*)/.exec(t);
    if (!m) continue;
    if (sel === null ? r === e : (() => { try { return e.matches(sel); } catch (x) { return false; } })()) return {on: id(e), name: name(e), selector: sel || '', prop: m[1], value: m[2].trim(), href: r.parentStyleSheet ? r.parentStyleSheet.href || '' : '', inline: sel === null};
  }
  return null;
}
const MAIN = 'button,input:not([type=hidden]),select,textarea,[role=button],[role=tab],[contenteditable=true]';
O.inView = () => {  // with the bars away, as the author sees it: which controls are on the first screen, and is that all there is?
  scrollTo(0, 0);
  const fits = root().scrollHeight <= H() + 20, out = [];
  for (const el of tappable()) {
    if (isLink(el) && !el.closest('nav,[role=navigation],[role=tablist],[class*=tab i],[class*=bar i]') && see(css(el).backgroundColor) < .5 && css(el).borderTopWidth === '0px') continue;
    if (el.closest('footer') && isLink(el) && !el.closest('nav')) continue;
    const r = box(el), fixed = around(el).fixed;
    if (!fits && !fixed || r[1] < 0 || r[1] + r[3] > H() + 1 || r[3] < 8 || faint(el)) continue;
    const h = at(Math.min(W() - 1, Math.max(0, r[0] + r[2] / 2)), r[1] + r[3] / 2);
    if (h && (inside(el, h) || inside(h, el))) out.push([id(el), fixed]);
  }
  if (locked('Y')) for (const t of texts()) if (t.r[1] > H() * .3 && t.r[1] + t.r[3] <= H() + 1 && !out.some(o => inside(O.els[o[0]], t.el))) out.push([id(t.el), false]);
  return out;
};
O.sunk = list => {  // and now with the bars: which of them lie behind the bar at the bottom?
  scrollTo(0, 0);
  const out = [];
  for (const [i, fixed] of list) {
    const el = O.els[i]; if (!el || !el.isConnected || !visible(el)) continue;
    const r = box(el), hid = r[1] + r[3] - H();
    if (hid < r[3] * .35) continue;
    if (lost(el, r) === null && fixed || around(el).boxes.some(([e, s]) => /auto|scroll/.test(s.overflowY) && e.scrollHeight - e.clientHeight - e.scrollTop >= hid)) continue;  // it can be scrolled up
    const why = tallRule(el);
    if (why) out.push(about(el, {rect: round(onPage(r)), px: Math.round(hid), fixed, words: !el.matches(TAP), why}));
  }
  return out;
};
O.safe = (side, px) => {  // the notch and the line at the bottom of the screen: only pages with viewport-fit=cover lie under them
  scrollTo(0, 0);
  const out = [];
  if (side === 'bottom') { for (const el of tappable()) { if (!around(el).fixed) continue; const r = box(el), t = own(el).length || el.querySelector('svg,img') ? inner(el) : r; if (Math.max(0, r[1] + r[3] - (H() - px)) > r[3] * .5 && t[1] + t[3] > H() - px + 4 && r[1] < H()) out.push(about(el, {rect: round(onPage(r)), side, px})); } }
  else for (const t of [...texts().map(t => ({el: t.el, r: t.r})), ...tappable().filter(el => !own(el).length).map(el => ({el, r: el.matches('input,select,textarea') ? box(el) : inner(el)}))]) { const d = side === 'left' ? px - t.r[0] : t.r[0] + t.r[2] - (W() - px); if (d > 12 && t.r[2] < W() * .9 && t.r[0] >= -2 && t.r[0] + t.r[2] <= W() + 2 && !around(t.el).boxes.some(([, s]) => /auto|scroll/.test(s.overflowX))) out.push(about(t.el, {rect: round(onPage(t.r)), side, px})); }
  return out.slice(0, 12);
};
const inner = el => { range.selectNodeContents(el); const r = range.getBoundingClientRect(); return r.width ? [r.left, r.top, r.width, r.height] : box(el); };

// ---------------------------------------------------------------- the line in <head>
O.meta = () => {
  const all = [...document.querySelectorAll('meta[name="viewport" i]')], m = all[all.length - 1];
  if (!m) return {missing: true, content: ''};
  const v = Object.fromEntries((m.content || '').split(/[,;]/).map(s => s.split('=').map(x => x.trim().toLowerCase())).filter(p => p[0]));
  return {missing: false, content: m.content, fixed: /^\d+/.test(v.width || '') ? v.width : v.width === undefined && v['initial-scale'] === undefined ? 'none' : '', locked: /^(no|0)$/.test(v['user-scalable'] || '') || v['maximum-scale'] !== undefined && parseFloat(v['maximum-scale']) < 2, cover: v['viewport-fit'] === 'cover', one: v['maximum-scale'] !== undefined && parseFloat(v['maximum-scale']) <= 1};
};

// ---------------------------------------------------------------- what only a mouse can see
const REVEAL = /(^|[;\s])(opacity|visibility|display|max-height|height|width|max-width|grid-template-rows|transform|translate|scale|clip-path|clip|top|left|right|bottom|margin[\w-]*|z-index)\s*:/;
O.hovers = () => {
  const out = new Map();
  for (const [r, sel, conds] of rules()) {
    if (!/(?<!\\):hover/.test(sel) || !REVEAL.test(r.style.cssText)) continue;
    const mouse = conds.some(c => /hover\s*:\s*hover|pointer\s*:\s*fine/.test(c));
    if (!conds.every(c => matchMedia(c.replace(/\(\s*(any-)?(hover\s*:\s*hover|pointer\s*:\s*fine)\s*\)/g, '(min-width: 0px)')).matches)) continue;
    let els; try { els = document.querySelectorAll(sel.replace(/(?<!\\):hover/g, '')); } catch (e) { continue; }
    for (const el of els) {
      if (out.has(el) || shown(el) || forEars(el) || el.matches('option,::backdrop')) continue;
      let p = /[+~]/.test(sel) ? el.previousElementSibling : null;
      if (!p || !shown(p)) { p = up(el); while (p && !shown(p)) p = up(p); }
      if (!p || p === document.body || p === document.documentElement) continue;
      const over = hovered(el, sel);
      if (over === false) continue;
      if (over && inside(p, over)) p = over;
      const controls = [el, ...el.querySelectorAll(TAP)].filter(e => e.matches(TAP)), text = words(el.textContent);
      if (!controls.length && text.length < 2 && (!el.querySelector('svg,img') || p.closest(TAP))) continue;  // a plus on a picture that can be tapped anyway
      if (!controls.length && text && words([p, ...p.querySelectorAll('*')].filter(e => !inside(el, e) && own(e).length && shown(e)).map(e => own(e).map(n => n.data).join(' ')).join(' ')).includes(text)) continue;  // the same words are there anyway
      out.set(el, {el, p, mouse, controls, text, sel});
    }
  }
  const list = [], seen = new Set();
  for (const [el, h] of out) {
    if ([...out.keys()].some(o => o !== el && inside(o, el))) continue;  // only the outermost one
    const sig = h.sel + '|' + name(el) + '|' + el.localName; if (seen.has(sig)) { list.find(x => x.sig === sig).count += 1; continue; }
    seen.add(sig);
    const n = h.controls.map(says).filter(Boolean), press = presser(h.p);
    const twin = [...h.p.querySelectorAll(TAP)].some(t => !inside(el, t) && shown(t) && (n.includes(says(t)) || /\b(more|options|menu|actions)\b|更多|操作|⋯|…|⋮/i.test(says(t))));
    list.push(about(el, {sig, count: 1, rect: round(onPage(box(h.p))), mouse: h.mouse, controls: n.slice(0, 4), least: h.controls.map(c => [c.offsetWidth, c.offsetHeight]).filter(b => b[0] > 1).sort((a, b) => a[0] * a[1] - b[0] * b[1])[0] || null, some: h.controls.length, text: h.text.slice(0, 60), selector: h.sel, twin, from: about(h.p, {}), press: press && {id: id(press), says: says(press), link: isLink(press) && !/^#?$|^javascript:/.test(press.getAttribute('href')) ? press.getAttribute('href') : '', risky: risky(press)}}));
  }
  return list.slice(0, 16);
};
function hovered(el, sel) {  // which box has to be under the mouse? false: that box cannot be seen itself
  let some = null;
  for (const one of sel.split(/,(?![^(]*\))/)) {
    const cut = one.search(/(?<!\\):hover/), rest = one.slice(cut + 6), before = one.slice(0, cut).trim();
    if (cut < 0 || !before || /[>+~]$/.test(before)) continue;
    const own_ = !/[\s>+~]/.test(rest.replace(/^(::?[\w-]+(\([^)]*\))?|\.[\w-]+|\[[^\]]*\])+/, '').trim() ? 'x ' : '');
    let box = null;
    try { if (!el.matches(one.replace(/(?<!\\):hover/g, ''))) continue; for (let e = own_ ? el : up(el); e; e = up(e)) if (e.matches(before)) { box = e; break; } } catch (e) { return null; }
    if (!box) return null;  // a neighbour, or something more unusual
    if (box === el ? visible(el) && +css(el).opacity < .1 && !faint(up(el)) && painted(el)[2] > 2 : shown(box)) return box;
    some = false;
  }
  return some;
}
function presser(p) {  // the thing with a name that a person would tap to open it
  if (p.matches(TAP) && !p.matches('tr,li,article')) return p;
  const first = kids(p).filter(shown)[0];
  if (first && first.matches('button,a,summary,[role=button],[aria-haspopup]') && p.closest('nav,header,[role=navigation],[role=menubar],menu,[class*=dropdown i],[class*=menu i]')) return first;
  return p.matches('[tabindex],[aria-haspopup]') || p.closest('nav,[role=navigation]') && own(p).length ? p : null;
}
O.scripted = () => {  // opened by a script when the mouse comes
  const out = [], seen = new Set();
  for (const el of walk(document.body)) {
    const q = props(el), v = el._vei || {};
    if (!(q.onMouseEnter || q.onMouseOver || q.onPointerEnter || v.onMouseenter || v.onMouseover || v.onPointerenter || el.hasAttribute('onmouseenter') || el.hasAttribute('onmouseover')) || !shown(el) || off(el)) continue;
    const sig = name(el) + '|' + (up(el) ? path(up(el)) : ''); if (seen.has(sig)) continue; seen.add(sig);
    const press = presser(el) || el;
    out.push(about(el, {rect: round(onPage(box(el))), press: {id: id(press), says: says(press), link: isLink(press) && !/^#?$/.test(press.getAttribute('href')) ? press.getAttribute('href') : '', risky: risky(press)}}));
  }
  return out.slice(0, 8);
};
O.away = i => { const r = O.els[i].getBoundingClientRect(); return [[W() - 2, H() - 2], [2, H() - 2], [W() - 2, 2], [2, 2]].find(([x, y]) => x < r.left - 4 || x > r.right + 4 || y < r.top - 4 || y > r.bottom + 4) || [W() - 2, H() - 2]; };  // a place for the mouse that is not on it
O.isShown = i => { const e = O.els[i]; return !!e && e.isConnected && shown(e); };

// ---------------------------------------------------------------- everything on one screen size
// An iPhone has other fonts than this computer, so a word may be wider here than there. How wide a letter of SAMPLE is on an iPhone, in em: normal and bold.
const SAMPLE = 'The orders of this week are ready to be sent, and 12 new ones came in today.';
const SF = [[12, .478, .506], [16, .458, .486], [20, .441, .47], [28, .429, .464], [40, .425, .46], [80, .415, .451]];  // the larger, the closer together
const FACES = [[/^(system-ui|-apple-system|blinkmacsystemfont|ui-sans-serif|sf pro( text| display)?)$/], [/^(helvetica( neue)?|arial|sans-serif)$/, .453, .482], [/^(times( new roman)?|serif)$/, .404, .427], [/^georgia$/, .441, .512], [/^verdana$/, .519, .575], [/^trebuchet ms$/, .46, .482], [/^pingfang (sc|tc|hk)$/, .478, .49], [/^(courier( new)?|menlo|monospace|ui-monospace|sf mono)$/, .601, .601]];
const UNKNOWN = /^(avenir|palatino|futura|gill sans|didot|baskerville|optima|american typewriter|copperplate|charter|cochin|hoefler|marker felt|noteworthy|papyrus|snell|zapfino|bradley|chalk|rockwell|impact|hiragino|heiti|songti|kaiti|apple |new york|kohinoor|arial (hebrew|rounded)|bodoni|savoye|party|dm sans$|ui-|cursive$|fantasy$|math$|emoji$|fangsong$)/;  // an iPhone has these as well, but nobody has measured them
function there(family, weight, px, sent) {  // null: nobody knows, or it comes with the page and is the same everywhere
  for (const n of family.split(',').map(n => n.trim().replace(/^["']|["']$/g, '').toLowerCase())) {
    if (sent.has(n) || UNKNOWN.test(n)) return null;
    const f = FACES.find(([r]) => r.test(n));
    if (f && f[1]) return weight >= 600 ? f[2] : f[1];
    if (f) { const i = Math.max(1, SF.findIndex(s => s[0] >= px)), [a, b] = px >= 80 ? [SF[5], SF[5]] : [SF[i - 1], SF[i]], t = a === b ? 0 : Math.max(0, (px - a[0]) / (b[0] - a[0])), at = k => a[k] + (b[k] - a[k]) * t; return at(1) + (at(2) - at(1)) * (weight - 400) / 300; }
  }
  return weight >= 600 ? .427 : .404;  // Times, when it has none of them
}
function letters(from) {  // how wide the letters are here, compared with an iPhone, and what makes them as narrow as there
  const probe = document.createElement('thumb-letters'), sent = new Set([...document.fonts].map(f => f.family.replace(/["']/g, '').toLowerCase())), seen = new Map(), out = [];
  let all = 0, sum = 0, narrower = false;
  probe.textContent = SAMPLE; document.documentElement.append(probe);
  try {
    for (const top of from || [document.body]) for (const el of walk(top)) {
      const t = words(own(el).map(n => n.data).join(' ')); if (!t) continue;
      const s = css(el), px = parseFloat(s.fontSize), k = [s.fontFamily, s.fontWeight, px].join('|');
      if (!seen.has(k)) {
        const far = px > 1 ? there(s.fontFamily, +s.fontWeight, px, sent) : null;
        probe.style.cssText = `all:initial;position:absolute;visibility:hidden;white-space:nowrap;font:${s.fontWeight} ${px}px ${s.fontFamily}`;
        seen.set(k, far && [probe.getBoundingClientRect().width / SAMPLE.length, far * px]);
      }
      const got = seen.get(k), part = t.replace(/[\u2e80-\uffef]|\p{Extended_Pictographic}/gu, '').length / t.length;  // Chinese is as wide everywhere
      const less = got && got[1] < got[0] * .985 ? (got[1] * .98 - got[0]) * part : 0;
      all += t.length; sum += t.length * (got ? 1 + (got[0] / got[1] - 1) * part : 1); narrower = narrower || less < 0;
      out.push([el, {'letter-spacing': (parseFloat(s.letterSpacing) || 0) + less + 'px'}]);
    }
  } finally { probe.remove(); }
  return {wider: all ? sum / all : 1, narrow: narrower ? out : null};
}
O.again = (roots, popup) => { const {narrow} = letters(roots && roots.map(i => O.els[i]).filter(e => e && e.isConnected)); return narrow ? trying(narrow, () => O.measure(roots, popup)) : null; };  // null: the letters are no wider here
O.measure = (roots, popup) => {
  const from = roots ? roots.map(i => O.els[i]).filter(e => e && e.isConnected && visible(e)) : null;
  if (from && !from.length) return null;
  if (!popup) root().scrollTo({left: 0, top: 0, behavior: 'instant'});
  const out = {w: W(), h: H()};
  if (!from) { out.wide = [{lane: null, ...O.wide()}, ...O.lanes().map(i => ({lane: i, ...O.wide(i)}))].filter(w => w.extra > 1); }
  const slides = from ? root().scrollWidth > W() + 1 && !locked('X') : out.wide.length;
  const list = texts(from), controls = tappable(from).filter(el => shown(el)), icons = [];
  for (const top of from || [document.body]) for (const el of walk(top)) { const p = el.matches('img,svg') && shown(el) && up(el); if (p && !controls.includes(p) && iconBox(p)) icons.push(p); }
  const chips = list.filter(t => { const s = css(t.el), b = box(t.el); return b[2] < W() * .6 && !t.el.matches(TAP) && (see(s.backgroundColor) > .5 || s.borderTopWidth !== '0px'); }).map(t => ({el: t.el, r: box(t.el), control: true}));  // a number in a circle: the circle counts
  out.cut = cutOff([...list, ...chips, ...[...controls, ...icons].map(el => ({el, r: box(el), control: true}))].filter(t => !(slides && t.r[0] + t.r[2] > W())), !!from);
  if (!popup && !from) out.seen = list.filter(t => shown(t.el) && !lost(t.el, t.r, true)).map(t => path(t.el)).slice(0, 3000);
  out.squeezed = squeezed(list);
  const edge = from ? [] : out.cut.filter(t => t.byId === null && !t.fixed && /left|right/.test(t.side));
  if (edge.length && locked('X')) {
    const w = O.wide(null, true), said = t => t.says || t.name;
    let c = w.causes.filter(c => { c.shut = edge.filter(t => inside(O.els[c.id], O.els[t.id])).map(said); return c.shut.length; });
    if (!c.length) { const well = healed(w.causes, edge); if (well.length) { c = w.causes; for (const x of c) x.shut = well.map(said); } }
    if (c.length) { out.wide.push({lane: null, extra: w.extra, causes: c}); const well = healed(c, edge); out.cut = out.cut.filter(t => !well.includes(t)); }  // one cause, not ten places
  }
  const wide = (out.wide || []).flatMap(w => w.causes).map(c => O.els[c.id]);
  out.over = overlaps(list, controls).filter(o => !wide.some(w => inside(w, O.els[o.id]) && inside(w, O.els[o.other.id])));
  out.cut = out.cut.filter(t => !wide.some(w => inside(w, O.els[t.id])));
  out.targets = targets(from);
  out.fields = fields(from);
  out.covered = from ? buried(from) : [...covered(true), ...covered(false)];
  return out;
};
O.rest = () => new Promise(done => {  // until nothing has changed for a moment after the size of the screen was changed
  let t; const o = new MutationObserver(() => { clearTimeout(t); t = setTimeout(end, 60); }), last = setTimeout(end, 900);
  function end() { clearTimeout(t); clearTimeout(last); o.disconnect(); done(1); }
  t = setTimeout(end, 60); o.observe(document.documentElement, {childList: true, subtree: true, attributes: true, characterData: true});
});
O.through = async () => {  // once down and up again, so that everything that waits for it is there
  const list = [root(), ...big()];
  for (const s of list) for (let y = 0, n = 0; y < s.scrollHeight && n < 14; y += H() * .8, n++) { s.scrollTo({top: y, behavior: 'instant'}); await new Promise(r => setTimeout(r, 25)); }
  for (const s of list) s.scrollTo({top: 0, behavior: 'instant'});
  return 1;
};

// ---------------------------------------------------------------- the layout as a list, to compare two visits
O.map = all => {
  const out = [], known = new Map(), slides = el => { if (!el || el === document.body) return false; if (!known.has(el)) known.set(el, css(el).animationName !== 'none' || LIST.test(cls(el)) || slides(up(el))); return known.get(el); };  // it moves by itself
  scrollTo(0, 0);
  for (const el of walk(document.body)) {
    if (out.length > 1500) break;
    if (!visible(el) || faint(el)) continue;
    const s = css(el);
    if (!(all && cls(el)) && !own(el).length && !el.matches('img,svg,video,canvas,input,select,textarea,button,iframe') && see(s.backgroundColor) < .05 && s.borderTopWidth === '0px' && s.boxShadow === 'none') continue;
    if (el.closest('svg') && el.localName !== 'svg') continue;
    out.push([path(el), el.localName, name(el), words(own(el).map(n => n.data).join(' ')).slice(0, 40), ...round(onPage(box(el))), Math.round(parseFloat(s.fontSize) * 10) / 10, slides(el) ? 1 : 0]);
  }
  return out;
};

// ---------------------------------------------------------------- pictures
const sheet = new CSSStyleSheet(), CALM = '*,*::before,*::after{transition:none!important;caret-color:transparent!important;scroll-behavior:auto!important}';
const LAYER = {page: '[data-thumb],[data-thumb] *{visibility:hidden!important}', bars: 'html,body{background:none!important}*:not([data-thumb]):not([data-thumb] *),*::backdrop{visibility:hidden!important}[data-thumb]{visibility:visible!important}'};
const spots = () => { const out = [document]; for (const e of document.querySelectorAll('*')) if (e.shadowRoot) out.push(e.shadowRoot); return out; };
const put = on => { for (const r of spots()) { const rest = [...r.adoptedStyleSheets].filter(s => s !== sheet); r.adoptedStyleSheets = on ? [...rest, sheet] : rest; } };
const frame = () => new Promise(r => { const t = setTimeout(r, 120); requestAnimationFrame(() => requestAnimationFrame(() => { clearTimeout(t); r(1); })); });
O.calm = async () => { sheet.replaceSync(CALM); put(true); for (const a of document.getAnimations()) try { const t = a.effect.getComputedTiming(); if (t.iterations !== Infinity) a.finish(); } catch (e) {} await frame(); return 1; };
O.layer = async what => {
  let n = 0;
  for (const e of document.querySelectorAll('body *')) if (css(e).position === 'fixed' && shown(e) && !e.parentElement.closest('[data-thumb]')) { const r = e.getBoundingClientRect(); if (r.bottom > 0 && r.top < H() && r.right > 0 && r.left < W()) { e.setAttribute('data-thumb', ''); n++; } }
  sheet.replaceSync(CALM + (LAYER[what] || '')); put(true); await frame(); return n;
};
O.free = () => { put(false); for (const e of document.querySelectorAll('[data-thumb]')) e.removeAttribute('data-thumb'); return 1; };
O.tall = () => { const s = root(); return [Math.max(W(), locked('X') ? 0 : s.scrollWidth), locked('Y') ? H() : s.scrollHeight]; };

// ---------------------------------------------------------------- menus and windows
const DANGER = /\b(delete|remove|destroy|erase|clear|reset|discard|pay|buy|purchase|check ?out|place order|subscribe|donate|submit|send|publish|post|save|confirm|log ?out|sign ?out|log ?in|sign ?in|unsubscribe|deactivate|archive|install|upgrade|transfer|withdraw|download|print|approve|reject|block|ban|run|deploy|restart|logout|signout|call|order now|book now)\b|(?<!已|最近|被)(?:删除|移除)|清空|重置|支付|付款|购买|结算|下单|提交|发送|发布|保存|确认|退出|注销|登录|订阅|下载|打印|部署|停止|拨打/i;
const HARM = /\b(delete|remove|destroy|trash|garbage|pay|payment|buy|purchase|checkout|cart|submit|send|publish|log ?out|sign ?out|unsubscribe|paper plane|floppy|credit card|arrow right from bracket)\b|🗑|🚪/i;
const spoken = s => s.replace(/[-_:/.]/g, ' ').replace(/([a-z])([A-Z])/g, '$1 $2');
const signs = el => spoken([...el.querySelectorAll('svg,i,img,use,span')].map(e => cls(e) + ' ' + (e.getAttribute('data-icon') || '') + ' ' + (e.getAttribute('data-lucide') || '') + ' ' + (e.getAttribute('href') || '') + ' ' + (e.getAttribute('alt') || '')).join(' '));
const label = el => { const out = []; for (const s of [el.getAttribute('aria-label'), el.title, el.innerText, el.value && el.localName === 'input' && el.type !== 'checkbox' ? el.value : ''].map(s => words(s || ''))) if (s && !out.some(o => o.toLowerCase().includes(s.toLowerCase()))) out.push(s); return out.join(' ').slice(0, 80); };
// After this somebody is signed out, or something is gone. Whole words only: "Blog offers", "Design outline" and "Recently deleted" are pages like any other.
const entire = s => new RegExp('(?<![\\p{L}\\p{N}])(?:' + s + ')(?![\\p{L}\\p{N}])', 'iu'), MY = '(?:my |your |the |this )?';
const OUT = entire('(?:log|sign)(?: me| you)? ?(?:out|off)|end ' + MY + 'session|sessions? (?:end|destroy|delete)|abmelden|ausloggen|uitloggen|d[ée]connecter|d[ée]connexion|cerrar sesi[óo]n|выйти');
const GONE = entire('delete|remove|destroy|erase|unsubscribe|deactivate|revoke|disconnect|terminate|(?:cancel|end|stop) ' + MY + '(?:subscription|plan|membership|trial|renewal|account|order|booking|reservation)|(?:close|disable) ' + MY + 'account|(?:empty|clear) ' + MY + '(?:cart|basket|bag|trash|bin|history)|leave ' + MY + '(?:team|group|organi[sz]ation|workspace|project|server|channel)');
const GONE_CJK = /退出|登出|注销|註銷|(?<!已|最近|被)(删除|刪除|移除)|取消(订阅|訂閱|会员|续订|续费|自动续费|套餐|订单|预约|预订|绑定|关注)|退订|停用(?!词)|(关闭|禁用)(账|帐)|解除绑定|解绑|清空|结束会话|断开连接|退群|ログアウト|サインアウト|로그아웃/;
const ASKS = /^\W*(how|why|what|when|where|can)\b|如何|怎么|怎样|为什么|说明|指南|教程|协议|须知/i;  // a page about it
const leaves = s => !ASKS.test(s) && (OUT.test(spoken(s)) || GONE.test(spoken(s)) || GONE_CJK.test(s));
// A link is opened, not pressed, and then nothing can stop it any more. So the words count, the address, the icon, and what the frameworks add.
const last = /\/(delete|remove|destroy|(log|sign)[-_]?(out|off))\/?$|\/[^/]+\/(approve|reject|cancel|archive|restart|deploy|run|clear|pay|buy|vote|follow|toggle)\/?$/i, asksFirst = '[data-confirm],[data-turbo-confirm],[data-method]:not([data-method=get i]),[data-turbo-method]:not([data-turbo-method=get i]),[onclick*="confirm("]';
const route = u => /^#!?\//.test(u.hash) ? u.hash : '';
const undoes = (a, u) => { const said = label(a), all = words(a.textContent || ''), at = (u.pathname + ' ' + u.search + ' ' + route(u)).replace(/[?&=+]|%[0-9a-f]{2}/gi, ' '), marks = spoken([a.id, cls(a), a.getAttribute('data-action') || ''].join(' ')); return a.matches(asksFirst) || last.test(u.pathname) || last.test(route(u)) || leaves(said) || all.length < 60 && leaves(all) || !ASKS.test(said) && (OUT.test(spoken(at)) || GONE.test(spoken(at))) || OUT.test(marks + ' ' + signs(a)) || GONE.test(marks) || !/\p{L}{2}/u.test(said + ' ' + all) && /\b(trash|garbage|bin|delete|remove)\b|🗑|🚪/i.test(signs(a) + ' ' + said) || /\badd to cart\b/i.test([spoken(at), said, marks].join(' ')); };
const leads = el => { if (!isLink(el) || /^#/.test(el.getAttribute('href'))) return false; try { return undoes(el, new URL(el.href)); } catch (e) { return false; } };
// not only by its words: on a phone they may be hidden, and only a bin is left
function risky(el) { const said = label(el), all = words(el.textContent || ''); return DANGER.test(said) || leaves(said) || all.length < 60 && (DANGER.test(all) || leaves(all)) || el.matches(asksFirst) || leads(el) || HARM.test(spoken([el.id, cls(el), el.getAttribute('name') || '', (el.getAttribute('onclick') || '').replace(/\.remove\w*\(/g, ''), el.getAttribute('formaction') || '', el.getAttribute('data-action') || ''].join(' ')) + ' ' + signs(el) + ' ' + (all.length < 60 ? spoken(all.replace(/_/g, ' ')) : '')) || /^(tel|sms|mailto):/i.test(el.getAttribute('href') || ''); }
O.spot = i => { const e = O.els[i]; if (!e || !e.isConnected) return null; let r = e.getBoundingClientRect(); const q = painted(e); if (r.top < 0 || r.bottom > H() || r.left < 0 || r.right > W() || q[3] < r.height * .7 || q[2] < r.width * .5) { e.scrollIntoView({block: 'center', inline: 'nearest', behavior: 'instant'}); r = e.getBoundingClientRect(); } if (r.width < 2 && e.labels && e.labels[0]) r = e.labels[0].getBoundingClientRect(); return [r.left + r.width / 2, r.top + r.height / 2]; };
O.hit = (i, x, y) => { const e = at(x, y), t = O.els[i]; return !!e && (e === t || inside(t, e) || inside(e, t) && e.matches('label,button,a,[role=button]') || [...(t.labels || [])].some(l => l === e || inside(l, e))); };  // would a tap there reach it?
O.riskyAt = (x, y) => { const e = at(x, y), t = e && e.closest(TAP); return !!t && risky(t); };
O.find = k => { let e = document.documentElement; for (const n of k.split('/')) { e = e && e.children[+n]; } return e ? id(e) : null; };
O.named = (k, said) => { const i = O.find(k); if (i !== null && label(O.els[i]) === said) return i; const t = O.tabs().find(t => t.label === said); return t ? t.id : i; };
// in the frame that all pages share, such as the bar on top: once is enough
const shared = el => { let yes = false; for (let e = up(el); e; e = up(e)) { if (e.matches('main,article,section,dialog,[role=main],[role=dialog]')) return false; if (e.matches('header,nav,aside,footer,[role=banner],[role=navigation],[class*=sidebar i],[class*=navbar i],[class*=topbar i]')) yes = true; } return yes; };
const OPENS = /\b(menu|more|options?|settings|preferences|filters?|sort|open|show|view|details|help|info|about|profile|account|notifications?|search|add|new|create|edit|compose|preview|shortcuts|choose|select|pick|invite|share)\b|菜单|更多|选项|设置|筛选|排序|打开|查看|详情|帮助|关于|账户|通知|搜索|新建|添加|新增|编辑|选择|分享|⋯|…|⋮|☰/i;
O.openers = extra => {
  const out = [], seen = new Set();
  for (const el of document.querySelectorAll('button,[role=button],summary,[aria-haspopup],[aria-expanded],[popovertarget],[role=combobox],[data-bs-toggle],[data-state=closed],[class*=burger i],[class*=menu-toggle i],[class*=nav-toggle i]')) {
    if (!shown(el) || off(el)) continue;
    const said = label(el), asked = extra && said.toLowerCase().includes(extra.toLowerCase());
    if (isLink(el) && !/^#?$/.test(el.getAttribute('href'))) continue;
    if (!asked && (risky(el) || said.length > 60 || el.form && el.type === 'submit')) continue;
    const pop = el.getAttribute('aria-haspopup'), told = el.localName === 'summary' && !el.parentElement.open || pop && pop !== 'false' || el.getAttribute('aria-expanded') === 'false' || el.hasAttribute('popovertarget') || el.getAttribute('data-state') === 'closed' || /dropdown|modal|offcanvas|collapse/.test(el.getAttribute('data-bs-toggle') || '') || /burger|menu-toggle|nav-toggle/i.test(cls(el));
    const icon = !said && el.querySelector('svg,i,img,span');
    if (!(asked || told || OPENS.test(said) && el.matches('button,[role=button]') || icon && el.matches('button,[role=button]'))) continue;
    const sig = said || name(el) + el.innerHTML.length;
    if (seen.has(sig)) continue;
    seen.add(sig);
    out.push({id: id(el), key: path(el), shared: shared(el), label: said || name(el), rect: round(onPage(box(el))), score: asked ? 5 : told ? 4 : said ? 2 : 1});
  }
  return out.sort((a, b) => b.score - a.score);
};
O.remember = () => { O.was = new Set([...walk(document.body)].filter(shown)); O.url = location.href; return O.was.size; };
O.fresh = () => {  // what is there now that was not there before: only the outermost ones
  const now = [...walk(document.body)].filter(e => !O.was.has(e) && shown(e)), set = new Set(now);
  const out = now.filter(e => { for (let p = up(e); p; p = up(p)) if (set.has(p)) return false; const r = e.getBoundingClientRect(); return r.width > 8 && r.height > 8 && r.bottom > 0 && r.top < H(); });
  return {ids: out.slice(0, 12).map(id), floats: out.some(e => floats(e)), controls: out.some(e => e.matches(TAP) || e.querySelector(TAP)), text: words(out.map(e => e.innerText || '').join(' ')).slice(0, 80), moved: location.href !== O.url};
};
const floats = e => { for (let p = e; p; p = up(p)) if (/fixed|absolute/.test(css(p).position)) return true; return e.localName === 'dialog' || [...e.querySelectorAll('*')].slice(0, 30).some(k => /fixed|absolute/.test(css(k).position) && k.getBoundingClientRect().height > 60); };
// a button that is probably the end of it. It is not tapped, so nobody claims that the window stays open
const END = /^\W*(apply|save|submit|send|confirm|continue|next|finish|start|update|create|add|search|show|see|view|choose|select|agree|accept|yes|log ?in|sign (in|up)|(应用|保存|提交|发送|确定|确认|继续|下一步|开始|更新|创建|添加|新建|搜索|查看|选择|同意|是|登录|注册))/i;
const CLOSE = /^\W*(close|dismiss|cancel|done|got it|ok(ay)?|back|no,? thanks|not now|later|skip|hide|x|×|✕|✖|⨯|✗|关闭|取消|完成|返回|知道了|好的?|以后再说|跳过|收起)\W*$/i, CROSS = /\b(close|dismiss|xmark|times|cross|lucide x|x icon|icon x)\b/i;
O.popup = list => {  // the window that has just opened: where is its panel, does it cover the page, how is it closed?
  const els = list.map(i => O.els[i]).filter(e => e && e.isConnected && shown(e));
  if (!els.length) return null;
  let cover = els.some(e => { for (const k of [e, ...[...e.querySelectorAll('*')].slice(0, 40)]) { const s = css(k), r = k.getBoundingClientRect(); if (/fixed|absolute/.test(s.position) && r.width >= W() * .98 && r.height >= H() * .95) return true; } return e.matches('dialog:modal') || inTop(e) && e.localName === 'dialog'; });
  const inOnes = els.flatMap(e => [e, ...e.querySelectorAll('*')]);
  let panel = inOnes.filter(e => { const r = e.getBoundingClientRect(), s = css(e); return r.width > 60 && r.height > 40 && (see(s.backgroundColor) > .8 || s.backgroundImage !== 'none') && !(r.width >= W() * .98 && r.height >= H() * .98 && !own(e).length && !e.querySelector(TAP)); }).sort((a, b) => (b.matches('[role=dialog],dialog,[class*=modal i] *,[class*=dialog i]') - a.matches('[role=dialog],dialog,[class*=modal i] *,[class*=dialog i]')) || b.getBoundingClientRect().width * b.getBoundingClientRect().height - a.getBoundingClientRect().width * a.getBoundingClientRect().height)[0] || els[0];
  const closers = inOnes.filter(e => e.matches(TAP) && visible(e) && !faint(e) && !off(e) && (CLOSE.test(label(e)) || !words(e.textContent) && CROSS.test(spoken(cls(e) + ' ' + (e.id || '')) + ' ' + signs(e)) || e.getAttribute('data-bs-dismiss') || e.getAttribute('data-dismiss')) && !risky(e));
  const typed = panel.querySelectorAll('input:not([type=hidden]):not([type=checkbox]):not([type=radio]),textarea').length;
  const r = panel.getBoundingClientRect(), rolls = [panel, ...panel.querySelectorAll('*'), ...(function* () { for (let e = up(panel); e; e = up(e)) yield e; })()].some(e => /auto|scroll/.test(css(e).overflowY) && e.scrollHeight > e.clientHeight + 1);
  const ends = inOnes.some(e => e.matches(TAP) && visible(e) && !faint(e) && !off(e) && !lost(e, box(e)) && END.test(label(e)));
  return {panel: about(panel, {rect: round(onPage(box(panel)))}), cover, ends, tall: Math.round(r.height), closers: closers.map(e => ({id: id(e), says: label(e) || '×', rect: round(box(e)), lost: lost(e, box(e))})), typed, rolls, fixed: around(panel).fixed || css(panel).position === 'fixed', submit: [...panel.querySelectorAll('button,[type=submit]')].filter(shown).map(says).filter(s => s && !CLOSE.test(s)).pop() || ''};
};
O.risky = risky;
O.outside = i => { const r = O.els[i].getBoundingClientRect(), tries = [[W() / 2, r.top / 2, r.top > 24], [W() / 2, (r.bottom + H()) / 2, H() - r.bottom > 24], [r.left / 2, H() / 2, r.left > 20], [(r.right + W()) / 2, H() / 2, W() - r.right > 20]]; const t = tries.find(t => t[2]); return t ? [t[0], t[1]] : null; };
O.still = list => list.some(i => O.isShown(i));

// ---------------------------------------------------------------- finding the way through the app
O.links = () => { const out = new Map(); for (const a of document.querySelectorAll('a[href]')) { let u; try { u = new URL(a.href); } catch (e) { continue; } if (u.origin !== location.origin || a.hasAttribute('download') || undoes(a, u) || /\.(pdf|zip|png|jpe?g|svg|webp|gif|mp4|csv|json|xml|txt|md|dmg|exe)$/i.test(u.pathname)) continue; const k = u.pathname + u.search + route(u); if (!out.has(k)) out.set(k, label(a)); } return [...out].slice(0, 200); };
// "New chat" in the bar at the side is no page: it makes something. If it opens something, it is tapped later, when nothing can be changed
const MAKES = /^\W*(new|create|add|compose|start|sync|refresh|import|export|invite|join|follow|like|vote|accept|generate)\b|^[^\p{L}]*(新建|新增|新对话|新聊天|新会话|添加|创建|开始|同步|刷新|导入|导出|邀请|加入|点赞|生成)/iu;
O.tabs = () => { const out = []; for (const el of document.querySelectorAll('nav button,aside button,[role=tablist] [role=tab],[role=navigation] button,header button,[class*=sidebar i] button,[class*=tabs i] button')) { const s = label(el); if (shown(el) && !off(el) && s && s.length < 28 && !risky(el) && !MAKES.test(s) && !(el.form && el.type === 'submit') && !el.hasAttribute('aria-haspopup') && !el.hasAttribute('aria-expanded') && el.getAttribute('aria-selected') !== 'true' && !/\b(dark|light|theme|menu|search)\b|深色|主题|菜单|搜索/i.test(s) && !(OPENS.test(s) && !el.closest('nav,aside,[role=tablist],[role=navigation]'))) out.push({id: id(el), key: path(el), label: s}); } return out.slice(0, 12); };
O.facts = () => ({words: words(document.body ? document.body.innerText : '').length, password: !!document.querySelector('input[type=password]'), fields: document.querySelectorAll('input:not([type=hidden]),select,textarea').length, letters: Math.round(letters().wider * 100), meta: O.meta(), shell: !!document.querySelector('#root,#app,#__next,[data-reactroot]')});
O.about = i => {  // where this element comes from, when the framework tells
  const el = O.els[i], out = {cls: cls(el), text: words(own(el).map(n => n.data).join(' ')).slice(0, 80), id: el.id, tag: el.localName, inline: el.getAttribute('style') || '', aria: el.getAttribute('aria-label') || el.getAttribute('alt') || el.getAttribute('placeholder') || '', around: []};
  for (let e = up(el), n = 0; e && e !== document.body && n < 10; e = up(e), n++) if (e.id || cls(e)) out.around.push({tag: e.localName, id: e.id, cls: cls(e), name: name(e)});
  for (let e = el, n = 0; e && n < 12; e = up(e), n++) {
    if (e.__svelte_meta && e.__svelte_meta.loc) { out.file = e.__svelte_meta.loc.file; if (!n) out.line = e.__svelte_meta.loc.line; break; }
    const k = Object.keys(e).find(k => k.startsWith('__reactFiber$'));
    if (k) { const f = e[k]; if (f._debugSource) { out.file = f._debugSource.fileName; if (!n) out.line = f._debugSource.lineNumber; break; } const st = f._debugStack && String(f._debugStack.stack || ''); if (st) { const m = st.split('\n').map(l => /(https?:\/\/[^\s)]+?):\d+:\d+/.exec(l)).filter(m => m && !/node_modules|\/@|\.vite\/|chunk-/.test(m[1]))[0]; if (m) { out.file = decodeURIComponent(new URL(m[1]).pathname); break; } } }
    const v = e.__vueParentComponent; if (v && v.type && v.type.__file) { out.file = v.type.__file; break; }
  }
  return out;
};
O.style = (i, p) => css(O.els[i]).getPropertyValue(p);
})();
