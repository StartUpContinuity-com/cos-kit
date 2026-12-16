#!/usr/bin/env python3
"""Operator tool for COS Kit brand alignment. Standard library only; offline.

Agents must not run this script without explicit user approval for the exact
command. Network fetching is NEVER done by this script: the user (or the agent,
with explicit consent) retrieves the website CSS / theme files first, then the
kit works on local files only.

Commands:
  css FILE                       Extract colours, custom properties and fonts from
                                 a CSS file; print a branding.json draft on stdout.
  theme FILE.docx|.pptx          Extract the Office theme colour scheme and the
                                 major/minor font pair from a document example
                                 (word/theme/theme1.xml or ppt/theme/themeN.xml);
                                 print a branding.json draft on stdout.
  contrast FG BG                 WCAG 2.x contrast ratio for two #rrggbb colours.
  check FILE                     Validate branding.json against the schema and
                                 warn on low-contrast text pairs.
  apply SRC.pmd DEST.pmd         Copy a .pmd template replacing the documented
      --config branding.json     default palette tokens with the user's brand.

branded styling contract (config/branding.json):
  {"schema": 1,
   "source": {"type": "css|site|documents", "origin": "...",
              "captured": "YYYY-MM-DD", "consent": "explicit-operator"},
   "palette": {"accent": "#rrggbb", "accent-soft": "#rrggbb",
               "marker": "#rrggbb", "marker-soft": "#rrggbb",
               "marker-ink": "#rrggbb", "rule": "#rrggbb",
               "muted": "#rrggbb", "chrome": "#rrggbb"},
   "fonts": {"body": "...", "heading": "..."},
   "notes": ["..."]}

Palette keys map onto the COS Kit default template tokens:
  accent      -> note border            (#2e6e5a)
  accent-soft -> note background        (#eef5f2)
  marker      -> guidance border        (#b8901f)
  marker-soft -> guidance background    (#fff8ea)
  marker-ink  -> guidance text          (#6a5200)
  rule        -> table rules / ink      (#333333)
  muted       -> captions, quotes       (#555555)
  chrome      -> running header/footer  (#666666)
"""
import argparse, json, re, sys
from pathlib import Path

SCHEMA_KEYS = {'schema', 'source', 'palette', 'fonts', 'notes'}
PALETTE_KEYS = ('accent', 'accent-soft', 'marker', 'marker-soft', 'marker-ink', 'rule', 'muted', 'chrome')
HEX = re.compile(r'#[0-9a-fA-F]{3}([0-9a-fA-F]{3})?\b')
RGB = re.compile(r'rgba?\(\s*(\d{1,3})\s*,\s*(\d{1,3})\s*,\s*(\d{1,3})\s*(?:,\s*([\d.]+)\s*)?\)')
HSL = re.compile(r'hsla?\(\s*(\d{1,3})\s*,\s*([\d.]+)%\s*,\s*([\d.]+)%\s*(?:,\s*([\d.]+)\s*)?\)')
CUSTOM = re.compile(r'(--[a-zA-Z0-9-]+)\s*:\s*([^;]+);')
FONT = re.compile(r'font-family\s*:\s*([^;}]+)')
GENERIC = {'serif', 'sans-serif', 'monospace', 'cursive', 'fantasy', 'system-ui', 'ui-serif', 'ui-sans-serif', 'ui-monospace'}
TOKEN_MAP = {'accent': '#2e6e5a', 'accent-soft': '#eef5f2', 'marker': '#b8901f', 'marker-soft': '#fff8ea',
             'marker-ink': '#6a5200', 'rule': '#333333', 'muted': '#555555', 'chrome': '#666666'}
TEXT_PAIRS = (('marker-ink', 'marker-soft'), ('muted', None), ('chrome', None))  # None -> white paper


def norm_colour(token):
    token = token.strip().lower()
    if HEX.fullmatch(token):
        return token if len(token) == 7 else '#' + ''.join(c * 2 for c in token[1:])
    m = RGB.fullmatch(token)
    if m:
        r, g, b = (max(0, min(255, int(m.group(i)))) for i in (1, 2, 3))
        return '#%02x%02x%02x' % (r, g, b)
    m = HSL.fullmatch(token)
    if m:
        h, s, v = int(m.group(1)) % 360, float(m.group(2)) / 100, float(m.group(3)) / 100
        c = (1 - abs(2 * v - 1)) * s
        x = c * (1 - abs((h / 60) % 2 - 1))
        mseg = (c, x, 0) if h < 60 else (x, c, 0) if h < 120 else (0, c, x) if h < 180 else \
               (0, x, c) if h < 240 else (x, 0, c) if h < 300 else (c, 0, x)
        mm = v - c / 2
        return '#%02x%02x%02x' % tuple(max(0, min(255, round((ch + mm) * 255))) for ch in mseg)
    return None


def luminance(hexcolour):
    def chan(c):
        c /= 255
        return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4
    r, g, b = (int(hexcolour[i:i + 2], 16) for i in (1, 3, 5))
    return 0.2126 * chan(r) + 0.7152 * chan(g) + 0.0722 * chan(b)


def contrast(fg, bg='#ffffff'):
    a, b = luminance(fg), luminance(bg)
    hi, lo = max(a, b), min(a, b)
    return (hi + 0.05) / (lo + 0.05)


def css_draft(path):
    text = Path(path).read_text(encoding='utf-8')
    freq, customs, fonts = {}, {}, []
    for m in CUSTOM.finditer(text):
        value = m.group(2).strip()
        colour = norm_colour(value)
        customs[m.group(1)] = colour or value
    for m in HEX.finditer(text):
        c = norm_colour(m.group(0))
        if c:
            freq[c] = freq.get(c, 0) + 1
    for m in RGB.finditer(text):
        c = norm_colour(m.group(0))
        if c:
            freq[c] = freq.get(c, 0) + 1
    for m in HSL.finditer(text):
        c = norm_colour(m.group(0))
        if c:
            freq[c] = freq.get(c, 0) + 1
    for m in FONT.finditer(text):
        for part in m.group(1).split(','):
            name = part.strip().strip('"\'')
            if name and name.lower() not in GENERIC and name not in fonts:
                fonts.append(name)
    ranked = sorted(freq.items(), key=lambda kv: -kv[1])
    strong = [c for c, n in ranked if n >= 2][:6] or [c for c, _ in ranked[:4]]
    def pick(pred, default):
        for c in strong:
            if pred(c):
                return c
        return default
    accent = pick(lambda c: luminance(c) < 0.45, strong[0] if strong else '#2e6e5a')
    accent_soft = pick(lambda c: 0.82 <= luminance(c) <= 0.96, '#eef5f2')
    draft = {'schema': 1,
             'source': {'type': 'css', 'origin': str(path), 'captured': '', 'consent': 'explicit-operator'},
             'palette': {'accent': accent, 'accent-soft': accent_soft,
                         'marker': pick(lambda c: luminance(c) < 0.6 and c != accent, accent),
                         'marker-soft': pick(lambda c: luminance(c) >= 0.9 and c != accent_soft, '#fff8ea'),
                         'marker-ink': pick(lambda c: luminance(c) < 0.3, '#333333'),
                         'rule': pick(lambda c: luminance(c) < 0.25, '#333333'),
                         'muted': pick(lambda c: 0.25 <= luminance(c) < 0.5, '#555555'),
                         'chrome': pick(lambda c: 0.35 <= luminance(c) < 0.55, '#666666')},
             'fonts': {'body': fonts[0] if fonts else '', 'heading': fonts[1] if len(fonts) > 1 else ''},
             'notes': ['draft extracted by scripts/brand.py css; review before apply',
                       'custom properties: ' + (json.dumps({k: v for k, v in list(customs.items())[:12]}) if customs else 'none'),
                       'colour frequency (ranked): ' + json.dumps([f'{c} x{n}' for c, n in ranked[:10]])]}
    return draft


def theme_draft(path):
    """Office theme extraction (ECMA-376 theme part): clrScheme + major/minor fonts."""
    import zipfile
    import xml.etree.ElementTree as ET
    p = Path(path)
    with zipfile.ZipFile(p) as z:
        candidates = [n for n in z.namelist() if re.fullmatch(r'(word|ppt)/theme/theme\d+\.xml', n)]
        if not candidates:
            raise SystemExit(f'no Office theme part found in {p.name}')
        xml = z.read(sorted(candidates)[0])
    ns = {'a': 'http://schemas.openxmlformats.org/drawingml/2006/main'}
    root = ET.fromstring(xml)
    scheme = root.find('.//a:clrScheme', ns)
    colours = {}
    if scheme is not None:
        for child in scheme:
            slot = child.tag.split('}')[1]
            val = child.find('a:srgbClr', ns)
            sysc = child.find('a:sysClr', ns)
            if val is not None:
                colours[slot] = norm_colour('#' + (val.get('val') or '').lower())
            elif sysc is not None and sysc.get('lastClr'):
                colours[slot] = norm_colour('#' + sysc.get('lastClr').lower())
    fonts = {}
    font_scheme = root.find('.//a:fontScheme', ns)
    if font_scheme is not None:
        for kind, tag in (('heading', 'a:majorFont'), ('body', 'a:minorFont')):
            el = font_scheme.find(tag, ns)
            if el is not None:
                latin = el.find('a:latin', ns)
                if latin is not None:
                    fonts[kind] = latin.get('typeface') or ''
    ordered = [c for c in (colours.get(k) for k in ('accent1', 'accent2', 'accent3', 'dk2', 'accent4', 'accent5', 'accent6')) if c]
    strong = ordered or [c for c in colours.values() if c]
    def pick(pred, default):
        for c in strong:
            if pred(c):
                return c
        return default
    accent = pick(lambda c: luminance(c) < 0.5, strong[0] if strong else '#2e6e5a')
    return {'schema': 1,
            'source': {'type': 'documents', 'origin': str(path), 'captured': '', 'consent': 'explicit-operator'},
            'palette': {'accent': accent,
                        'accent-soft': pick(lambda c: 0.82 <= luminance(c) <= 0.96, '#eef5f2'),
                        'marker': pick(lambda c: luminance(c) < 0.6 and c != accent, accent),
                        'marker-soft': pick(lambda c: luminance(c) >= 0.9 and c != colours.get('lt1'), '#fff8ea'),
                        'marker-ink': colours.get('dk1') or pick(lambda c: luminance(c) < 0.3, '#333333'),
                        'rule': colours.get('dk2') or colours.get('dk1') or '#333333',
                        'muted': pick(lambda c: 0.25 <= luminance(c) < 0.5, '#555555'),
                        'chrome': pick(lambda c: 0.35 <= luminance(c) < 0.55, '#666666')},
            'fonts': {'body': fonts.get('body', ''), 'heading': fonts.get('heading', '')},
            'notes': ['draft extracted from the Office theme part (theme colour scheme + major/minor fonts); review before apply',
                      'theme slots: ' + json.dumps({k: v for k, v in colours.items() if v})]}


def check_config(path):
    d = json.loads(Path(path).read_text(encoding='utf-8'))
    errors, warnings = [], []
    missing_schema = SCHEMA_KEYS - set(d)
    if missing_schema:
        errors.append('missing keys: ' + ', '.join(sorted(missing_schema)))
    if d.get('schema') != 1:
        errors.append('schema must be 1')
    pal = d.get('palette', {})
    for key in PALETTE_KEYS:
        value = pal.get(key)
        if not value or not re.fullmatch(r'#[0-9a-f]{6}', str(value)):
            errors.append(f'palette.{key} must be lowercase #rrggbb')
    src = d.get('source', {})
    if src.get('consent') != 'explicit-operator':
        errors.append('source.consent must record explicit-operator consent')
    if not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(src.get('captured', ''))):
        errors.append('source.captured must be YYYY-MM-DD')
    if not errors:
        for fg, bg in TEXT_PAIRS:
            ratio = contrast(pal[fg], pal[bg] if bg else '#ffffff')
            if ratio < 4.5:
                warnings.append(f'{fg} on {bg or "white"}: contrast {ratio:.2f}:1 below 4.5:1 — consider a darker ink')
    for w in warnings:
        print('WARN', w)
    for e in errors:
        print('FAIL', e)
    print('branding.json', 'OK' if not errors else 'INVALID')
    return 1 if errors else 0


def apply_brand(src, dest, config):
    d = json.loads(Path(config).read_text(encoding='utf-8'))
    pal = d.get('palette', {})
    text = Path(src).read_text(encoding='utf-8')
    replaced = 0
    for key, token in TOKEN_MAP.items():
        value = pal.get(key)
        if value and value != token:
            replaced += text.count(token)
            text = text.replace(token, value)
    dest = Path(dest)
    if dest.exists():
        print('Refusing to overwrite existing file: ' + str(dest), file=sys.stderr)
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(text, encoding='utf-8')
    print(f'wrote {dest} with {replaced} colour tokens rebranded (fonts recorded, not injected: PMD templates stay text-only)')
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('css'); q.add_argument('file')
    q = sub.add_parser('theme'); q.add_argument('file')
    q = sub.add_parser('contrast'); q.add_argument('fg'); q.add_argument('bg', nargs='?', default='#ffffff')
    q = sub.add_parser('check'); q.add_argument('file')
    q = sub.add_parser('apply'); q.add_argument('src'); q.add_argument('dest'); q.add_argument('--config', required=True)
    a = p.parse_args(argv)
    if a.cmd == 'css':
        print(json.dumps(css_draft(a.file), indent=2, ensure_ascii=False))
        return 0
    if a.cmd == 'theme':
        print(json.dumps(theme_draft(a.file), indent=2, ensure_ascii=False))
        return 0
    if a.cmd == 'contrast':
        fg, bg = norm_colour(a.fg), norm_colour(a.bg)
        if not fg or not bg:
            print('colours must be #rgb/#rrggbb/rgb()/hsl()', file=sys.stderr)
            return 2
        print(f'{a.fg} on {a.bg}: {contrast(fg, bg):.2f}:1')
        return 0
    if a.cmd == 'check':
        return check_config(a.file)
    if a.cmd == 'apply':
        return apply_brand(a.src, a.dest, a.config)
    return 2


if __name__ == '__main__':
    sys.exit(main())
