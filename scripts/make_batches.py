"""Split a source language file into translation batches.

usage: python make_batches.py --source en_us.json --work WORKDIR
         [--old th_th.json]          existing (older) translation, given to translators as th_old
         [--exclude REGEX ...]       keys to leave out (names that stay in the source language, etc.)
         [--names-from REGEX ...]    keys whose source values are proper names to keep untranslated
         [--names-file names.txt]    extra proper names, one per line
         [--budget 26000]            characters per batch (source + old)
         [--csv-key key --csv-text text]

Writes WORKDIR/batches/bNN.json (list of {key, en, th_old?}), WORKDIR/proper_names.txt and WORKDIR/meta.json.
The JSON field is called "en" for the source text whatever the source language is.
"""
import argparse, json, os, re, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import lang_io

ap = argparse.ArgumentParser()
ap.add_argument('--source', required=True); ap.add_argument('--work', required=True)
ap.add_argument('--old'); ap.add_argument('--exclude', nargs='*', default=[])
ap.add_argument('--names-from', nargs='*', default=[]); ap.add_argument('--names-file')
ap.add_argument('--budget', type=int, default=26000)
ap.add_argument('--csv-key', default='key'); ap.add_argument('--csv-text')
a = ap.parse_args()

src = lang_io.read(a.source, a.csv_key, a.csv_text)
old = lang_io.read(a.old, a.csv_key, a.csv_text, po_value='msgstr') if a.old else {}
exc = [re.compile(x) for x in a.exclude]
nf = [re.compile(x) for x in a.names_from]

names = {v for k, v in src.items() if any(r.search(k) for r in nf) and v.strip()}
if a.names_file: names |= {l.strip() for l in open(a.names_file, encoding='utf-8') if l.strip()}

keys = [k for k, v in src.items() if isinstance(v, str) and v.strip() and not any(r.search(k) for r in exc)]
os.makedirs(os.path.join(a.work, 'batches'), exist_ok=True)
os.makedirs(os.path.join(a.work, 'out'), exist_ok=True)
batches, cur, size = [], [], 0
for k in keys:
    n = len(src[k]) + len(old.get(k) or '')
    if cur and size + n > a.budget: batches.append(cur); cur, size = [], 0
    cur.append(k); size += n
if cur: batches.append(cur)
for i, b in enumerate(batches, 1):
    items = []
    for k in b:
        it = {'key': k, 'en': src[k]}
        if old.get(k) and old[k] != src[k]: it['th_old'] = old[k]
        items.append(it)
    json.dump(items, open(os.path.join(a.work, 'batches', f'b{i:02d}.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
open(os.path.join(a.work, 'proper_names.txt'), 'w', encoding='utf-8').write('\n'.join(sorted(names)))
json.dump({'source': os.path.abspath(a.source), 'old': a.old and os.path.abspath(a.old), 'keys': len(keys),
           'batches': len(batches)}, open(os.path.join(a.work, 'meta.json'), 'w'), indent=1)
print(f'{len(keys)} keys -> {len(batches)} batches; {len(names)} proper names; sizes {[len(b) for b in batches]}')
