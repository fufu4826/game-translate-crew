"""Merge reviewed batches back into a language file of any supported format.

usage: python merge.py WORKDIR --out th_th.json
         [--base file]          start from this file (e.g. the old translation or the source); default: source
         [--template file]      keep this file's layout (nested JSON/YAML, comments in .lang/.properties, CSV columns)
         [--name-map map.json]  {"English name": "replacement"} applied inside translated text (word boundaries)
         [--csv-key key --csv-text text]
"""
import argparse, glob, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lang_io

ap = argparse.ArgumentParser()
ap.add_argument('work'); ap.add_argument('--out', required=True); ap.add_argument('--base'); ap.add_argument('--template')
ap.add_argument('--name-map'); ap.add_argument('--csv-key', default='key'); ap.add_argument('--csv-text')
a = ap.parse_args()

meta = json.load(open(os.path.join(a.work, 'meta.json')))
base = lang_io.read(a.base or meta['source'], a.csv_key, a.csv_text, po_value='msgstr' if a.base else 'msgid')
tr = {}
for f in sorted(glob.glob(os.path.join(a.work, 'out', 'b*.json'))): tr.update(json.load(open(f, encoding='utf-8')))
nm = json.load(open(a.name_map, encoding='utf-8')) if a.name_map else {}
pat = re.compile(r'(?<![A-Za-z0-9])(' + '|'.join(re.escape(n) for n in sorted(nm, key=len, reverse=True)) + r')(?![A-Za-z0-9-])') if nm else None
out = dict(base); n_names = 0
for k, v in tr.items():
    if pat: v, c = pat.subn(lambda m: nm[m.group(1)], v); n_names += c
    out[k] = v
base_path = a.base or meta['source']
tpl = a.template or (base_path if lang_io.fmt_of(base_path) == lang_io.fmt_of(a.out) else None)
lang_io.write(a.out, out, template=tpl, csv_key=a.csv_key, csv_text=a.csv_text)
print(f'wrote {a.out}: {len(out)} keys, {len(tr)} translated, {n_names} name replacements')
