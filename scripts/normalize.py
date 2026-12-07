"""Apply one-term-per-concept rules to every translated batch (edits WORKDIR/out/*.json in place).

usage: python normalize.py WORKDIR rules.json [--dry]

rules.json: [{"from": "ผงะ", "to": "ชะงัก"},
             {"from": "พันธมิตร", "to": "เพื่อนร่วมทีม", "keys": "^(battle|move)\\."},
             {"regex": "เบอร์รี่?", "to": "Berry"},
             {"keys": "^starter\\.region\\.", "use_source": true}]
"from"/"regex" replace text; "keys" limits a rule to matching keys; "use_source" copies the source text.
Spaces are added between target-script text and Latin words a rule inserts, and double spaces collapse.
Back up out/ first (the script does it: out_before_normalize/).
"""
import json, glob, os, re, sys, shutil

work, rules_p = sys.argv[1], sys.argv[2]
dry = '--dry' in sys.argv
rules = json.load(open(rules_p, encoding='utf-8'))
src = {}
for f in glob.glob(os.path.join(work, 'batches', '*.json')):
    for it in json.load(open(f, encoding='utf-8')): src[it['key']] = it['en']
if not dry:
    bk = os.path.join(work, 'out_before_normalize')
    if not os.path.exists(bk): shutil.copytree(os.path.join(work, 'out'), bk)
NONLATIN = r'[^\x00-\x7f\s]'
total = 0
for f in sorted(glob.glob(os.path.join(work, 'out', 'b*.json'))):
    o = json.load(open(f, encoding='utf-8')); n = 0
    for k, v in o.items():
        nv = v
        for r in rules:
            if r.get('keys') and not re.search(r['keys'], k): continue
            if r.get('use_source') and k in src: nv = src[k]; continue
            if 'regex' in r: nv = re.sub(r['regex'], r['to'], nv)
            elif 'from' in r: nv = nv.replace(r['from'], r['to'])
            if re.match(r'^[A-Za-z][\w .\'-]*$', r.get('to', '')):
                t = re.escape(r['to'])
                nv = re.sub(f'(?<={NONLATIN}){t}', ' ' + r['to'], nv)
                nv = re.sub(f'{t}(?={NONLATIN})', r['to'] + ' ', nv)
        nv = re.sub(r' {2,}', ' ', nv)
        if nv != v:
            n += 1
            if dry: print(k, '|', v[:70], '->', nv[:70])
            else: o[k] = nv
    if not dry: json.dump(o, open(f, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
    total += n
print('changed values:', total, '(dry run)' if dry else '')
