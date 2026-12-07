"""Read and write game language files as a flat {key: text} dict.

Supported: .json (flat or nested), .lang / .properties / .ini-style (key=value), .csv / .tsv (key column +
text column), .yaml / .yml (flat or nested, needs PyYAML), .po / .pot (msgctxt+msgid as key).
Nested keys are flattened with '.' (JSON/YAML); writing back keeps the original structure when a template file
of the same format is given.
"""
import csv, json, os, re, io

def fmt_of(path):
    ext = os.path.splitext(path)[1].lower()
    return {'.json': 'json', '.lang': 'kv', '.properties': 'kv', '.ini': 'kv', '.txt': 'kv', '.csv': 'csv',
            '.tsv': 'tsv', '.yaml': 'yaml', '.yml': 'yaml', '.po': 'po', '.pot': 'po'}.get(ext, 'json')

# ---------- flatten helpers ----------
def _flatten(obj, prefix='', out=None):
    out = {} if out is None else out
    if isinstance(obj, dict):
        for k, v in obj.items(): _flatten(v, f'{prefix}.{k}' if prefix else str(k), out)
    elif isinstance(obj, list):
        for i, v in enumerate(obj): _flatten(v, f'{prefix}[{i}]', out)
    elif isinstance(obj, str):
        out[prefix] = obj
    return out

def _set_path(root, key, value):
    parts = re.findall(r'[^.\[\]]+|\[\d+\]', key)
    cur = root
    for i, p in enumerate(parts):
        last = i == len(parts) - 1
        if p.startswith('['):
            idx = int(p[1:-1])
            if last: cur[idx] = value
            else: cur = cur[idx]
        else:
            if last: cur[p] = value
            else: cur = cur[p]

def _is_flat_json(obj):
    return isinstance(obj, dict) and all(isinstance(v, str) for v in obj.values())

# ---------- read ----------
def read(path, csv_key='key', csv_text=None, po_value='msgid'):
    """po_value: 'msgid' reads a .po/.pot as source text, 'msgstr' reads its translations."""
    f = fmt_of(path)
    raw = open(path, encoding='utf-8-sig').read()
    if f == 'json':
        obj = json.loads(raw)
        return dict(obj) if _is_flat_json(obj) else _flatten(obj)
    if f == 'kv':
        out = {}
        for line in raw.splitlines():
            s = line.strip()
            if not s or s.startswith(('#', ';', '!')) or '=' not in s: continue
            k, v = s.split('=', 1)
            out[k.strip()] = v.strip().replace('\\n', '\n') if path.endswith('.properties') else v.strip()
        return out
    if f in ('csv', 'tsv'):
        rows = list(csv.DictReader(io.StringIO(raw), delimiter='\t' if f == 'tsv' else ','))
        if not rows: return {}
        cols = list(rows[0].keys())
        text = csv_text or next((c for c in cols if c != csv_key), cols[-1])
        return {r[csv_key]: r[text] or '' for r in rows}
    if f == 'yaml':
        import yaml
        return _flatten(yaml.safe_load(raw) or {})
    if f == 'po':
        out = {}
        for ctx, mid, mstr in _po_entries(raw):
            if mid == '': continue
            out[(ctx + '\u0004' if ctx else '') + mid] = mid if po_value == 'msgid' else (mstr or '')
        return out
    raise ValueError(f'unknown format: {path}')

def _po_unq(s):
    return json.loads(s) if s.startswith('"') else s

def _po_entries(raw):
    ctx = mid = mstr = None; cur = None
    entries = []
    for line in raw.splitlines() + ['']:
        s = line.strip()
        if s.startswith('msgctxt '):
            if mid is not None: entries.append((ctx or '', mid, mstr or '')); ctx = mid = mstr = None
            ctx = _po_unq(s[8:]); cur = 'ctx'
        elif s.startswith('msgid '):
            if mid is not None and cur != 'ctx': entries.append((ctx or '', mid, mstr or '')); ctx = mstr = None
            mid = _po_unq(s[6:]); cur = 'id'
        elif s.startswith('msgstr '):
            mstr = _po_unq(s[7:]); cur = 'str'
        elif s.startswith('"'):
            v = _po_unq(s)
            if cur == 'ctx': ctx += v
            elif cur == 'id': mid += v
            elif cur == 'str': mstr += v
        elif s == '' and mid is not None:
            entries.append((ctx or '', mid, mstr or '')); ctx = mid = mstr = None; cur = None
    return entries

# ---------- write ----------
def write(path, data, template=None, csv_key='key', csv_text=None):
    """Write {key: text}. With a template file of the same format, keep its layout and only swap values."""
    f = fmt_of(path)
    if f == 'json':
        if template and not _is_flat_json(json.load(open(template, encoding='utf-8-sig'))):
            obj = json.load(open(template, encoding='utf-8-sig'))
            for k, v in data.items():
                try: _set_path(obj, k, v)
                except (KeyError, IndexError, TypeError): pass
        else:
            obj = data
        json.dump(obj, open(path, 'w', encoding='utf-8'), ensure_ascii=False, indent=2); return
    if f == 'kv':
        esc = (lambda v: v.replace('\n', '\\n')) if path.endswith('.properties') else (lambda v: v)
        if template:
            lines = []
            for line in open(template, encoding='utf-8-sig').read().splitlines():
                s = line.strip()
                if s and not s.startswith(('#', ';', '!')) and '=' in s:
                    k = s.split('=', 1)[0].strip()
                    if k in data: line = f'{k}={esc(data[k])}'
                lines.append(line)
        else:
            lines = [f'{k}={esc(v)}' for k, v in data.items()]
        open(path, 'w', encoding='utf-8').write('\n'.join(lines) + '\n'); return
    if f in ('csv', 'tsv'):
        d = '\t' if f == 'tsv' else ','
        if template:
            rows = list(csv.DictReader(open(template, encoding='utf-8-sig'), delimiter=d))
            cols = list(rows[0].keys()) if rows else [csv_key, csv_text or 'text']
            text = csv_text or next((c for c in cols if c != csv_key), cols[-1])
            for r in rows:
                if r[csv_key] in data: r[text] = data[r[csv_key]]
        else:
            cols = [csv_key, csv_text or 'text']
            rows = [{cols[0]: k, cols[1]: v} for k, v in data.items()]
        with open(path, 'w', encoding='utf-8', newline='') as fh:
            w = csv.DictWriter(fh, fieldnames=cols, delimiter=d); w.writeheader(); w.writerows(rows)
        return
    if f == 'yaml':
        import yaml
        if template:
            obj = yaml.safe_load(open(template, encoding='utf-8-sig')) or {}
            for k, v in data.items():
                try: _set_path(obj, k, v)
                except (KeyError, IndexError, TypeError): pass
        else:
            obj = data
        yaml.safe_dump(obj, open(path, 'w', encoding='utf-8'), allow_unicode=True, sort_keys=False); return
    if f == 'po':
        out = []
        q = lambda s: json.dumps(s, ensure_ascii=False)
        for k, v in data.items():
            ctx, mid = (k.split('\u0004', 1) if '\u0004' in k else (None, k))
            if ctx: out.append(f'msgctxt {q(ctx)}')
            out += [f'msgid {q(mid)}', f'msgstr {q(v)}', '']
        open(path, 'w', encoding='utf-8').write('msgid ""\nmsgstr ""\n"Content-Type: text/plain; charset=UTF-8\\n"\n\n' + '\n'.join(out))
        return
    raise ValueError(f'unknown format: {path}')
