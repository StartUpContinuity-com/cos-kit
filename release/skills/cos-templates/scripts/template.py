#!/usr/bin/env python3
"""Operator tool for the COS Kit template library. Standard library only; offline.

Agents must not run this script without explicit user approval for the exact
command: read templates and replace placeholders by editing text instead.

Commands:
  list [--family FAMILY]                  List catalogue entries.
  show ID                                 Print one catalogue entry and its file path.
  validate [PATH...]                      Validate index consistency and PMD structure
                                          (default: whole library).
  check-index                             Validate only index <-> file consistency.
  instantiate ID --out PATH [--set K=V]   Copy a template replacing {{PLACEHOLDER}}s.
      [--strict]                          With --strict, refuse to leave placeholders.

Validation is structural (container, section order, meta discipline, forms, assets,
body images, placeholders) against the PMD 0.1 draft. It is not a full body-grammar
or layout checker; the reference implementation's `pmd check` remains the complete
validator for authored output.
"""
import argparse, base64, json, re, sys
from pathlib import Path

DEFAULT_LIB = Path(__file__).resolve().parents[1] / 'assets' / 'templates'
REQUIRED_ENTRY_FIELDS = ('id', 'title', 'family', 'format', 'version', 'use_when', 'standard_basis', 'file')
HEADER = '%PMD-0.1'
END = '%PMD:end'
SECTION_ORDER = ('meta', 'body', 'style', 'asset', 'layout', 'form', 'comments', 'signature')
REQUIRED_SECTIONS = ('meta', 'body')
UNIQUE_SECTIONS = ('meta', 'body', 'style', 'layout', 'form', 'comments', 'signature')
META_KEY = re.compile(r'^([a-z][a-z0-9-]*):\s*(.+)$')
META_SINGLE = {'title', 'date', 'lang', 'subject'}
DATE = re.compile(r'^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}:\d{2}(Z|[+-]\d{2}:\d{2}))?$')
LANG = re.compile(r'^[A-Za-z]{2,3}(-[A-Za-z0-9]{1,8})*$')
NAME = re.compile(r'^[a-z][a-z0-9-]*$')
ASSET_MARKER = re.compile(r'^%PMD:asset\s+([a-z0-9][a-z0-9._-]*)\s+([a-z0-9.+-]+/[a-z0-9.+-]+)\s+(utf8|base64)\s*$')
KNOWN_MEDIA = {'image/png', 'image/jpeg', 'image/svg+xml', 'font/ttf', 'font/otf'}
PAGE_SIZES = {'a4', 'a5', 'letter', 'legal', 'landscape'}
PLACEHOLDER = re.compile(r'\{\{([A-Z][A-Z0-9_]*)\}\}')
FIELD_RE = re.compile(r':field\{name=([a-z][a-z0-9-]*)')
CHECK_RE = re.compile(r':check\{name=([a-z][a-z0-9-]*)')
CHOICE_RE = re.compile(r':choice\{name=([a-z][a-z0-9-]*)\s+value=([a-z0-9-]+)')
IMAGE_RE = re.compile(r'!\[[^\]]*\]\(([^)]+)\)')
LINK_RE = re.compile(r'(?<!!)\[[^\]]*\]\(([^)\s]+)\)')
SCHEME_RE = re.compile(r'^[a-zA-Z][a-zA-Z0-9+.-]*:')
ATTR_LANG_RE = re.compile(r'\{[^}]*?lang=([^\s"}]+)')
FENCE_RE = re.compile(r'^(`{3,})')
DELIM_RE = re.compile(r'^\|(\s*:?-+:?\s*\|)+$')
B64 = re.compile(r'^[A-Za-z0-9+/]+={0,2}$')


def load_index(lib=DEFAULT_LIB):
    entries = json.loads((lib / 'index.json').read_text(encoding='utf-8'))
    if not isinstance(entries, list) or not entries:
        raise SystemExit('index.json must be a non-empty JSON array')
    ids = [e.get('id') for e in entries]
    if len(set(ids)) != len(ids):
        raise SystemExit('Duplicate template id in index.json')
    for e in entries:
        missing = [f for f in REQUIRED_ENTRY_FIELDS if f not in e]
        if missing:
            raise SystemExit(f"index entry {e.get('id', '?')} missing fields: {', '.join(missing)}")
        if e['format'] != 'pmd':
            raise SystemExit(f"index entry {e['id']} has unsupported format {e['format']}")
        if e['file'] != e['id'] + '.pmd':
            raise SystemExit(f"index entry {e['id']} file field must be '<id>.pmd'")
        if not isinstance(e['standard_basis'], list) or not e['standard_basis']:
            raise SystemExit(f"index entry {e['id']} needs at least one standard_basis entry")
        for basis in e['standard_basis']:
            if not (isinstance(basis, dict) and basis.get('label') and basis.get('url')):
                raise SystemExit(f"index entry {e['id']} standard_basis entries need label and url")
    return entries


def validate_pmd(path):
    """Structural PMD 0.1 validation. Returns (errors, warnings, placeholder_keys)."""
    errors, warnings = [], []

    def error(message):
        errors.append(message)

    def warn(message):
        warnings.append(message)

    raw = path.read_bytes()
    if raw.startswith(b'\xef\xbb\xbf'):
        error('UTF-8 BOM is not allowed')
    if b'\r' in raw:
        error('CR found; PMD requires LF-only line endings')
    text = raw.decode('utf-8')
    lines = text.splitlines()
    if not lines or lines[0] != HEADER:
        error('first line must be exactly ' + HEADER)
        return errors, warnings, []
    if not text.endswith('\n') or not text.rstrip('\n').endswith(END):
        error('file must end with a %PMD:end line followed by a newline')

    # Locate every section marker line; content of a section is up to the next marker.
    markers = []  # (line_index, kind, asset_match_or_None)
    for i, line in enumerate(lines):
        if i == 0 or not line.startswith('%PMD'):
            continue
        m = ASSET_MARKER.match(line)
        if m:
            markers.append((i, 'asset', m))
        elif line.startswith('%PMD:'):
            name = line[5:].split(' ')[0]
            if name == 'end':
                markers.append((i, 'end', None))
            else:
                markers.append((i, name, None))
        else:
            error(f'line {i + 1}: line starting %PMD must be a section marker (%PMD:<name>)')

    names = [k for _, k, _ in markers if k not in ('asset', 'end')]
    asset_count = sum(1 for _, k, _ in markers if k == 'asset')
    for kind in names:
        if kind not in SECTION_ORDER:
            error(f'unknown section %PMD:{kind}')
    for req in REQUIRED_SECTIONS:
        if req not in names:
            error(f'missing required %PMD:{req} section')
    for uniq in UNIQUE_SECTIONS:
        if names.count(uniq) > 1:
            error(f'duplicate %PMD:{uniq} section')
    if names and names[0] != 'meta':
        error('%PMD:meta must be the first section')
    order = [(3 if k == 'asset' else SECTION_ORDER.index(k)) for _, k, _ in markers if k in SECTION_ORDER or k == 'asset']
    if order != sorted(order):
        error('section order violates PMD 0.1 (meta, body, style, asset*, layout, form, comments, signature)')

    def content(kind, occurrence=0):
        seen = -1
        for idx, (i, k, _m) in enumerate(markers):
            if k == kind:
                seen += 1
                if seen == occurrence:
                    nxt = markers[idx + 1][0] if idx + 1 < len(markers) else len(lines)
                    return lines[i + 1:nxt]
        return []

    # Meta discipline.
    single_seen = set()
    meta = content('meta')
    if not [l for l in meta if l.strip()]:
        error('%PMD:meta section is empty')
    for offset, line in enumerate(meta):
        if not line.strip():
            continue
        m = META_KEY.match(line)
        if not m:
            error(f'meta line {offset + 1}: expected "key: value"')
            continue
        key, value = m.group(1), m.group(2).strip()
        if not NAME.match(key):
            error(f'meta line {offset + 1}: key must match [a-z][a-z0-9-]*')
        if key in META_SINGLE:
            if key in single_seen:
                error(f'meta line {offset + 1}: repeated single-value key {key}')
            single_seen.add(key)
        if PLACEHOLDER.fullmatch(value.strip()):
            pass  # template placeholder; format is checked once the document is filled in
        elif key == 'date' and not DATE.match(value):
            error(f'meta line {offset + 1}: date must be YYYY-MM-DD (optionally a T time with zone)')
        elif key == 'lang' and not LANG.match(value):
            error(f'meta line {offset + 1}: lang must be a language tag like en or pt-BR')

    # Body: images, links, attributes, field/choice/check declarations, tables, placeholders.
    body = content('body')
    if not [l for l in body if l.strip()]:
        error('%PMD:body section is empty')
    body_text = '\n'.join(body)
    asset_names = [m.group(1) for _i, _k, m in markers if k_asset(m)]
    if len(set(asset_names)) != len(asset_names):
        error('duplicate asset id')
    heading_ids, fields, checks, choices = {}, {}, {}, {}
    for offset, line in enumerate(body):
        for target in IMAGE_RE.findall(line):
            if not target.startswith('asset:'):
                error(f'body line {offset + 1}: image target must be asset:<id>, got {target}')
            elif target[6:] not in asset_names:
                error(f'body line {offset + 1}: image references unknown asset {target[6:]}')
        for m in LINK_RE.finditer(line):
            if m.start() > 0 and line[m.start() - 1] == '!':
                continue  # already checked as an image
            target = m.group(1)
            if not (target.startswith('#') or target.startswith('asset:') or SCHEME_RE.match(target)):
                error(f'body line {offset + 1}: link target needs a URL scheme or an in-document #id: {target}')
        for hid in re.finditer(r'\{#([a-z0-9-]+)', line):
            heading_ids.setdefault(hid.group(1), 0)
            heading_ids[hid.group(1)] += 1
        for m in ATTR_LANG_RE.finditer(line):
            if not LANG.match(m.group(1)):
                error(f'body line {offset + 1}: lang attribute must be a language tag like en or pt-BR')
        if re.search(r':page\s*\[', line):
            error(f'body line {offset + 1}: :page directive takes no content')
        if re.match(r'^#{1,6} .*' + PLACEHOLDER.pattern + r'\s*$', line):
            warn(f'body line {offset + 1}: placeholder at the end of a heading could be parsed as an attribute block; add a trailing word')
    for hid, count in heading_ids.items():
        if count > 1:
            error(f'duplicate id {hid}')
    for m in FIELD_RE.finditer(body_text):
        if m.group(1) in fields:
            error(f'duplicate field name {m.group(1)}')
        fields[m.group(1)] = True
    for m in CHECK_RE.finditer(body_text):
        if m.group(1) in checks or m.group(1) in fields:
            error(f'field name {m.group(1)} is used more than once')
        checks[m.group(1)] = True
    for m in CHOICE_RE.finditer(body_text):
        choices.setdefault(m.group(1), []).append(m.group(2))
    clashes = (set(fields) & set(checks)) | (set(fields) & set(choices)) | (set(checks) & set(choices))
    for name in sorted(clashes):
        error(f'field name {name} is used by more than one of field/check/choice')
    check_tables(body, error, warn)

    # Form answers must reference declared fields.
    seen_answers = set()
    for offset, line in enumerate(content('form')):
        if not line.strip():
            continue
        m = META_KEY.match(line)
        if not m or not NAME.match(m.group(1) if m else ''):
            error(f'form line {offset + 1}: expected "name: value" with a lowercase name')
            continue
        name, value = m.group(1), m.group(2).strip()
        if name in seen_answers:
            error(f'form line {offset + 1}: duplicate answer for {name}')
        seen_answers.add(name)
        if name in choices:
            if value not in choices[name]:
                error(f'form line {offset + 1}: value not among declared choices for {name}')
        elif name in checks:
            if value not in ('yes', 'no'):
                error(f'form line {offset + 1}: check {name} must be yes or no')
        elif name not in fields:
            error(f'form line {offset + 1}: answer for undeclared field {name}')

    # Assets: media types and payload encodings.
    for i, kind, m in markers:
        if kind != 'asset':
            continue
        aid, media, enc = m.group(1), m.group(2), m.group(3)
        if media not in KNOWN_MEDIA:
            warn(f'asset {aid}: media type {media} outside the known set')
        if enc == 'base64':
            nxt = next((j for j, k2, _m2 in markers if j > i), len(lines))
            compact = ''.join(lines[i + 1:nxt]).strip()
            if not compact or not B64.match(compact) or len(compact) % 4:
                error(f'asset {aid}: invalid base64 payload')
            else:
                try:
                    base64.b64decode(compact, validate=True)
                except Exception:
                    error(f'asset {aid}: base64 payload does not decode')

    # Style: light structural checks only (full CSS-subset checking needs the renderer).
    style = '\n'.join(content('style'))
    if style.strip():
        if style.count('{') != style.count('}'):
            error('style section braces are unbalanced')
        for token in ('!important', 'display:'):
            if token in style:
                error(f'style section uses unsupported construct {token.rstrip(":")}')
        m = re.search(r'@page\s*\{[^}]*?size:\s*([^;}]+)', style)
        if m:
            for token in m.group(1).lower().split():
                if token not in PAGE_SIZES and not re.match(r'^\d+(\.\d+)?(mm|cm|in|pt)$', token):
                    warn(f'style section: unknown @page size token {token}')

    placeholders = sorted({m.group(1) for m in PLACEHOLDER.finditer(text)})
    return errors, warnings, placeholders


def k_asset(m):
    return m is not None


def split_cells(line):
    """Split one pipe-table row into cells on unescaped pipes (PMD escaping rule)."""
    return re.split(r'(?<!\\)\|', line.strip())[1:-1]


def check_tables(body, error, warn):
    """Pipe-table cell-count discipline: one delimiter row, every row same cell count."""
    in_fence, fence_len, run = 0, 0, []

    def flush(rows):
        if not rows:
            return
        delims = [i for i, (_o, line) in enumerate(rows) if DELIM_RE.match(line.strip())]
        if not delims:
            warn('pipe-delimited lines form a table with no delimiter row; review manually')
            return
        d = delims[0]  # the delimiter row is the first delimiter-shaped row; later dash-shaped rows are data
        if d == 0:
            error('table needs at least one header row above the delimiter row')
        expected = len(split_cells(rows[d][1]))
        for off, line in rows:
            got = len(split_cells(line))
            if got != expected:
                error(f'body line {off + 1}: table row has {got} cells, expected {expected}')

    for off, line in enumerate(body):
        m = FENCE_RE.match(line)
        if m:
            if in_fence:
                if len(m.group(1)) == fence_len:
                    in_fence = 0
            else:
                in_fence, fence_len = 1, len(m.group(1))
            flush(run)
            run = []
            continue
        if in_fence:
            continue
        stripped = line.strip()
        if stripped.startswith('|') and stripped.endswith('|') and len(stripped) > 1:
            run.append((off, line))
        else:
            flush(run)
            run = []
    flush(run)
    if in_fence:
        error('unclosed fenced code block')


def cmd_list(args, lib=DEFAULT_LIB):
    for e in load_index(lib):
        if args.family and e['family'] != args.family:
            continue
        print(f"{e['id']:32} {e['family']:16} v{e['version']}  {e['title']}")
    return 0


def cmd_show(args, lib=DEFAULT_LIB):
    for e in load_index(lib):
        if e['id'] == args.id:
            print(json.dumps(e, indent=2, ensure_ascii=False))
            print('path:', lib / e['file'])
            return 0
    print('Unknown template id: ' + args.id, file=sys.stderr)
    return 1


def cmd_validate(args, lib=DEFAULT_LIB):
    entries = load_index(lib)
    failures = 0
    targets = [(str(p), Path(p)) for p in args.paths] if args.paths else [(e['file'], lib / e['file']) for e in entries]
    for label, path in targets:
        if not path.is_file():
            print(f'FAIL {label}: file missing')
            failures += 1
            continue
        errors, warnings, found = validate_pmd(path)
        for w in warnings:
            print(f'WARN {label}: {w}')
        if errors:
            failures += 1
            for e in errors:
                print(f'FAIL {label}: {e}')
        else:
            print(f'OK   {label} (placeholders: {", ".join(found) if found else "-"})')
    print(f'{len(targets) - failures}/{len(targets)} valid')
    return 1 if failures else 0


def cmd_check_index(args, lib=DEFAULT_LIB):
    entries = load_index(lib)
    failures = 0
    files = sorted(p.name for p in lib.glob('*.pmd'))
    indexed = sorted(e['file'] for e in entries)
    for f in sorted(set(files) - set(indexed)):
        print(f'FAIL {f}: on disk but not in index.json')
        failures += 1
    for f in sorted(set(indexed) - set(files)):
        print(f'FAIL {f}: in index.json but missing on disk')
        failures += 1
    print(f'index consistent: {len(entries)} entries, {len(files)} files')
    return 1 if failures else 0


def cmd_instantiate(args, lib=DEFAULT_LIB):
    entry = next((e for e in load_index(lib) if e['id'] == args.id), None)
    if entry is None:
        print('Unknown template id: ' + args.id, file=sys.stderr)
        return 1
    text = (lib / entry['file']).read_text(encoding='utf-8')
    values = {}
    for pair in args.set or []:
        if '=' not in pair:
            print('--set expects KEY=VALUE', file=sys.stderr)
            return 2
        key, value = pair.split('=', 1)
        values[key.strip().upper()] = value

    def sub(m):
        return values.get(m.group(1), m.group(0))

    out = PLACEHOLDER.sub(sub, text)
    remaining = sorted({m.group(1) for m in PLACEHOLDER.finditer(out)})
    if args.strict and remaining:
        print('Refusing to write: unfilled placeholders ' + ', '.join(remaining), file=sys.stderr)
        return 1
    dest = Path(args.out)
    if dest.exists():
        print('Refusing to overwrite existing file: ' + str(dest), file=sys.stderr)
        return 1
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(out, encoding='utf-8')
    print(f'wrote {dest} from {entry["id"]} v{entry["version"]}')
    if remaining:
        print('unfilled placeholders: ' + ', '.join(remaining))
    return 0


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = p.add_subparsers(dest='cmd', required=True)
    q = sub.add_parser('list'); q.add_argument('--family')
    q = sub.add_parser('show'); q.add_argument('id')
    q = sub.add_parser('validate'); q.add_argument('paths', nargs='*')
    sub.add_parser('check-index')
    q = sub.add_parser('instantiate'); q.add_argument('id'); q.add_argument('--out', required=True)
    q.add_argument('--set', action='append'); q.add_argument('--strict', action='store_true')
    a = p.parse_args(argv)
    return {'list': cmd_list, 'show': cmd_show, 'validate': cmd_validate,
            'check-index': cmd_check_index, 'instantiate': cmd_instantiate}[a.cmd](a)


if __name__ == '__main__':
    sys.exit(main())
