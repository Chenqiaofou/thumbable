"""Find the line in the project that a size on the screen comes from, and how this project writes its layout."""
import base64
import json
import os
import re
import urllib.parse
from pathlib import Path

STYLES = ('.css', '.scss', '.sass', '.less', '.styl', '.pcss')
VIEWS = ('.jsx', '.tsx', '.js', '.ts', '.mjs', '.vue', '.svelte', '.astro', '.html', '.htm', '.erb', '.php', '.twig', '.njk', '.hbs', '.ejs', '.jinja', '.j2', '.liquid', '.mdx', '.heex', '.razor', '.cshtml', '.pug')
AWAY = {'node_modules', 'dist', 'build', 'out', 'coverage', 'vendor', 'thumbable', 'owlight', '__pycache__', 'venv', 'target', 'bower_components', 'storybook-static', 'test-results', 'playwright-report'}


def local(name):
    """The name that is written in the file, for a class of CSS modules."""
    m = re.fullmatch(r'_(.+?)_[\w-]{5}(?:_\d+)?', name) or re.fullmatch(r'[\w-]+?-module__[\w-]+?__([\w-]+)', name) or re.fullmatch(r'[A-Za-z][\w-]*?_([\w-]+?)__(?=[\w-]*[A-Z\d])[\w-]{5}', name)
    return m[1] if m else name


def names(cls):
    """The classes that a person has written, without the marks of a compiler."""
    return [local(c) for c in cls.split() if len(c) > 1 and not re.fullmatch(r's-[\w-]{10,}|svelte-[\w-]+', c)]


def flat(s): return re.sub(r'\s+', '', s).lower().replace('"', "'").replace('0.', '.')


class Project:
    def __init__(self, root):
        self.root, self.text = Path(root).resolve(), {}
        for folder, inside, files in os.walk(self.root):
            inside[:] = sorted(d for d in inside if d not in AWAY and not d.startswith('.'))
            for f in sorted(files):
                p = Path(folder) / f
                if p.suffix.lower() not in STYLES + VIEWS or f.endswith(('.min.js', '.min.css', '.d.ts')) or len(self.text) >= 5000: continue
                try:
                    if p.stat().st_size < 700_000: self.text[p.relative_to(self.root).as_posix()] = p.read_text(encoding='utf-8', errors='replace')
                except OSError: pass
        for n in [n for n, t in self.text.items() if n.endswith(('.css', '.js', '.mjs')) and (len(t) > 3000 and len(t) / (t.count('\n') + 1) > 400 or re.match(r'\s*/\*!? *(! )?tailwindcss v', t))]: del self.text[n]  # made by a tool, so nobody mends it there
        self.lines = {n: t.split('\n') for n, t in self.text.items()}
        self.site = ''  # the folder that is shown, when it is one with plain HTML files
        self.maps = {}
        try: self.package = json.loads((self.root / 'package.json').read_text(encoding='utf-8'))
        except (OSError, ValueError): self.package = {}
        self.deps = {**(self.package.get('dependencies') or {}), **(self.package.get('devDependencies') or {})}

    # ------------------------------------------------------------ where a CSS declaration is written

    def named(self, address):
        """The file of this project behind an address or a path."""
        if not address: return None
        path = urllib.parse.unquote(urllib.parse.urlparse(address).path if '://' in address else address.split('?')[0]).replace('\\', '/')
        try:
            inside = Path(path).resolve().relative_to(self.root).as_posix()
            if inside in self.text: return inside
        except (ValueError, OSError): pass
        parts = [p for p in path.split('/') if p not in ('', '.', '..', '@fs')]
        if not parts or '.' not in parts[-1]: parts.append('index.html')
        if self.site and '/'.join([self.site, *parts]) in self.text: return '/'.join([self.site, *parts])
        for n in range(len(parts)):
            tail = '/'.join(parts[n:])
            if tail in self.text: return tail
            found = [f for f in self.text if f.endswith('/' + tail)]
            if len(found) == 1: return found[0]
            if found and n == len(parts) - 1: return None
        return None

    def declared(self, selector, prop, value, hint=None, line=None):
        """'src/app.css', 12 for a declaration, or None."""
        want, camel = flat(value), re.sub(r'-(\w)', lambda m: m[1].upper(), prop)
        named = re.compile(r'(^|[^\w-])(' + '|'.join(re.escape(n) for n in dict.fromkeys((prop, camel, prop.split('-')[0]))) + r')\s*:')
        if hint and line and hint in self.lines and 0 < line <= len(self.lines[hint]):
            near = ''.join(self.lines[hint][line - 1:line + 1])
            if named.search(near) and (want[:24] in flat(near) or value[:3] in near): return hint, line
        last = [w for w in re.findall(r'[\w-]{2,}', re.sub(r':[\w-]+(\([^)]*\))?', '', (selector or '').replace('\\', '')).split(',')[0])][-2:]
        best, top = None, 0
        for name in ([hint] if hint in self.text else []) + [n for n in self.text if n != hint]:
            lines = self.lines[name]
            for i, row in enumerate(lines):
                if not named.search(row): continue
                bare = flat(row)
                exact = want[:40] in bare
                if not exact and not ('vh' in value and 'vh' in bare): continue
                score = (1 if exact else .5) + (2 if name == hint else 0)
                before = ' '.join(lines[max(0, i - 25):i + 1])
                head = before.rsplit('{', 1)[0].rsplit('}', 1)[-1] if '{' in before else ''
                score += 4 * all(w in head for w in last) + any(w in before for w in last) if last else 0
                if score > top: best, top = (name, i + 1), score
            if best and best[0] == hint and top >= 6: break
        return best if top >= 3 or best and top >= 2 and hint else None

    def mapped(self, url_or_data, line, column, fetch):
        """Through a source map: the file and the line that a person wrote."""
        if url_or_data not in self.maps:
            try:
                raw = base64.b64decode(url_or_data.split(',', 1)[1]) if url_or_data.startswith('data:') and 'base64' in url_or_data[:80] else fetch(url_or_data)
                data = json.loads(raw)
                self.maps[url_or_data] = together(data)
            except (ValueError, KeyError, OSError, IndexError, TypeError): self.maps[url_or_data] = None
        got = self.maps[url_or_data]
        if not got or line >= len(got[1]): return None, None
        row = [s for s in got[1][line] if s[0] <= column] or got[1][line][:1]
        if not row: return None, None
        return self.named(got[0][row[-1][1]]), row[-1][2] + 1

    # ------------------------------------------------------------ where an element is written

    def near(self, about):
        """The box around an element that a library has made: (file, line, name of the box), or None."""
        for a in about.get('around', []):
            got = self.element(dict(a, page=about.get('page'), file=about.get('file')))
            if got and got[1]: return got[0], got[1], a['name']
        return None

    def element(self, about):
        """The file and line of the element, as near as it can be told. about = what page.js knows."""
        hint = self.named(about.get('file')) if about.get('file') else None
        if hint and about.get('line'): return hint, about['line']
        cls, text = about.get('cls', ''), about.get('text', '')
        words = names(cls)
        best, top = None, 0
        page = self.named(about.get('page')) if about.get('page') else None  # plain HTML: the address is the file
        for file in ([hint] if hint else ([page] if page else []) + [n for n in self.text if n != page and n.endswith(VIEWS) and not (page and n.endswith(('.html', '.htm'))) and not re.search(r'\.(test|spec|stories|config)\.', n)]):
            for i, row in enumerate(self.lines[file]):
                score = 0
                if words:
                    if cls in row or len(words) > 1 and ' '.join(words) in row: score += 6
                    else:
                        have = sum(1 for c in words if re.search(r'(?<![\w-])' + re.escape(c) + r'(?![\w-])', row))
                        if have: score += 5 * have / len(words) if have == len(words) or len(words) > 3 and have / len(words) > .7 else 0
                if about.get('id') and re.search(r'id=["\'{`]+' + re.escape(about['id']), row): score += 6
                if len(text) > 2 and text[:40] in row: score += 4
                if len(about.get('aria', '')) > 2 and about['aria'] in row: score += 4
                if score and re.search('<' + re.escape(about.get('tag', '')) + r'\b', row): score += 1
                if score > top: best, top = (file, i + 1), score
        if top >= 4: return best
        if words: return (hint, None) if hint else None  # its class is not written here, so a script or a library has made it
        tag, only = re.compile('<' + re.escape(about.get('tag', '')) + r'(?=[\s>/])', re.I), []
        for file in [hint] if hint else [n for n in self.text if n.endswith(VIEWS)]: only += [(file, i + 1) for i, row in enumerate(self.lines[file]) if tag.search(row)]
        only = [x for x in only if x[0] == page] or only
        return only[0] if len(only) == 1 else ((hint, None) if hint else None)

    def holds(self, file, line, word):
        """The line near here where this class is written."""
        rows = self.lines.get(file, [])
        for d in range(0, 12):
            for i in {(line or 1) - 1 + d, (line or 1) - 1 - d}:
                if 0 <= i < len(rows) and re.search(r'(?<![\w:/-])' + re.escape(word) + r'(?![\w/-])', rows[i]): return i + 1
        return line

    # ------------------------------------------------------------ how this project does it

    def facts(self):
        d, css = self.deps, '\n'.join(t for n, t in self.text.items() if n.endswith(STYLES) or n.endswith(('.vue', '.svelte', '.html', '.htm', '.astro')))
        both = css + '\n'.join(t for n, t in self.text.items() if n.endswith(('.jsx', '.tsx', '.js', '.ts')))
        out = dict(tailwind=0, libs=[], cssinjs='', next='next' in d, breaks=[])
        if 'tailwindcss' in d or '@tailwindcss/vite' in d or '@tailwindcss/browser' in both or 'cdn.tailwindcss.com' in both or re.search(r'@import\s+["\']tailwindcss|@tailwind\s+base', css):
            out['tailwind'] = 4 if re.search(r'@import\s+["\']tailwindcss|@tailwindcss/(vite|postcss|browser)', both + json.dumps(d)) or re.match(r'[^\d]*4(\.|$)', str(d.get('tailwindcss', ''))) else 3
        for name, dep in (('MUI', '@mui/material'), ('Chakra UI', '@chakra-ui/react'), ('Ant Design', 'antd'), ('Mantine', '@mantine/core'), ('Element Plus', 'element-plus'), ('Vuetify', 'vuetify'), ('Naive UI', 'naive-ui'), ('Bootstrap', 'bootstrap'), ('daisyUI', 'daisyui'), ('Radix Themes', '@radix-ui/themes')):
            if dep in d: out['libs'].append(name)
        if 'Bootstrap' not in out['libs'] and re.search(r'bootstrap(@5|[./]5|\.min\.css)', both): out['libs'].append('Bootstrap')
        if (self.root / 'components.json').exists(): out['libs'].append('shadcn/ui')
        for name in ('styled-components', '@emotion/styled', '@emotion/react', 'styled-jsx', '@vanilla-extract/css', '@stitches/react'):
            if name in d: out['cssinjs'] = name; break
        found = re.findall(r'@media[^{]*?\(\s*(max|min)-width:\s*([\d.]+(?:px|em|rem))', css)
        out['breaks'] = [f'({a}-width: {b})' for a, b in sorted(set(found), key=lambda x: -found.count(x))][:3]
        return out

    def head(self, page=None):
        """The file and the line where <head> is written."""
        own = self.named(page) if page else None
        names = [own] if own and re.search(r'<html|<head|<!doctype', self.text[own], re.I) else sorted(self.text, key=lambda n: (n.count('/'), n))
        for pattern in (r'name=["\']viewport', r'export\s+const\s+viewport\b', r'<head[\s>]', r'<html', r'export\s+const\s+metadata\b'):
            for n in names:
                if not n.endswith(VIEWS): continue
                for i, row in enumerate(self.lines[n]):
                    if re.search(pattern, row, re.I): return n, i + 1
        return None

    # ------------------------------------------------------------ without a browser: what looks wrong in the code

    def guess(self):
        """What often goes wrong on a phone, read line by line, so only a guess."""
        out = []
        pages = [n for n in self.text if n.endswith(('.html', '.htm')) and re.search(r'<head[\s>]', self.text[n], re.I)]
        for n in pages:
            if not re.search(r'name=["\']viewport', self.text[n]): out.append((n, 1, 'no <meta name="viewport">'))
        for name, rows in self.lines.items():
            if re.search(r'\.(test|spec|stories|config)\.', name): continue
            for i, row in enumerate(rows):
                for m in re.finditer(r'(?<![\w-])(min-width|width|minWidth)\s*[:=]\s*\{?["\']?(\d{3,4})(px)?\b', row):
                    if int(m[2]) > 390 and '@media' not in row and 'screens' not in row and 'viewport' not in row: out.append((name, i + 1, m[0].strip()))
                for m in re.finditer(r'(?<![\w-])(?:min-)?w-\[(\d{3,4})px\]', row):
                    if int(m[1]) > 390: out.append((name, i + 1, m[0]))
                m = re.search(r'(?<![\w-])(h-screen|(?:min-)?height\s*:\s*100vh)\b', row)
                if m: out.append((name, i + 1, m[0]))
                if re.search(r'user-scalable\s*=\s*(no|0)|maximum-scale\s*=\s*1\b', row): out.append((name, i + 1, 'zooming is turned off'))
                if re.search(r'group-hover:(opacity-100|visible|block|flex)', row) and not re.search(r'pointer-coarse|hover:none', row): out.append((name, i + 1, 'appears only under a mouse: ' + re.search(r'group-hover:[\w-]+', row)[0]))
        return out


def together(data):
    """One source map, also when it is written in sections."""
    if 'sections' not in data: return data['sources'], decode(data['mappings'])
    names, rows = [], []
    for part in data['sections']:
        at, m = part['offset'], part['map']
        for n, row in enumerate(decode(m['mappings'])):
            while len(rows) <= at['line'] + n: rows.append([])
            rows[at['line'] + n] += [(c + (at['column'] if n == 0 else 0), f + len(names), l) for c, f, l in row]
        names += m['sources']
    return names, rows


def decode(text):
    """The letters of a source map as rows of (column, file, line)."""
    table = {c: i for i, c in enumerate('ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789+/')}
    rows, file, line = [], 0, 0
    for row in text.split(';'):
        out, column = [], 0
        for part in row.split(',') if row else []:
            values, shift, value = [], 0, 0
            for c in part:
                n = table[c]
                value += (n & 31) << shift
                if n & 32: shift += 5
                else: values.append(-(value >> 1) if value & 1 else value >> 1); shift = value = 0
            column += values[0]
            if len(values) >= 4: file += values[1]; line += values[2]; out.append((column, file, line))
        rows.append(out)
    return rows
