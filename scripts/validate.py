"""Mechanical checks on translated batches -> WORKDIR/flags/bNN.json and a summary.

usage: python validate.py WORKDIR [bNN ...] [--script thai|cjk|cyrillic|arabic|hangul|latin|any]

Flags per key: missing, placeholder (printf %s %1$s %d, {0} {name}, §x colour codes, \\n, <tags>, [tags]),
number (digit sets differ: often fine when words became digits), name:X (a proper name from proper_names.txt
in the source is missing in the translation), not-translated (no target-script letters although the source has
words), long (translation much longer than source: may overflow UI), extra-name:X (a Latin proper name in the
translation that the source does not have: a wrong character/place), dup (same translation as a key whose source
is different: copied or templated text).
Junk guard: a batch whose translations are much less varied than its sources (distinct translations / distinct
sources < --min-variety, default 0.85), or whose dup/extra-name keys pass --max-junk (default 10%), is marked
REJECT: re-run it, do not review it. Exit code 2 when any batch is rejected.
"""
import json, os, re, sys, glob

SCRIPTS = {'thai': '[฀-๿]', 'cjk': '[぀-ヿ一-鿿]', 'hangul': '[가-힯]',
           'cyrillic': '[Ѐ-ӿ]', 'arabic': '[؀-ۿ]', 'latin': '[A-Za-zÀ-ÿ]', 'any': '.'}
PH = re.compile(r'%(?:\d+\$)?[-+ 0#]*\d*(?:\.\d+)?[sdfiuxXc%]|%\d+\$|\{[A-Za-z0-9_.:]*\}|§.|\\n|\n|<[^<>]{1,40}>|\[/?[a-zA-Z][^\[\]]{0,30}\]')
NUM = re.compile(r'\d+(?:[.,]\d+)?')

def main():
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    script = 'thai'
    if '--script' in sys.argv: script = sys.argv[sys.argv.index('--script') + 1]; args.remove(script) if script in args else None
    def opt(name, default):
        if name in sys.argv:
            v = sys.argv[sys.argv.index(name) + 1]
            if v in args: args.remove(v)
            return float(v)
        return default
    min_variety = opt('--min-variety', 0.85); max_junk = opt('--max-junk', 0.10)
    work = args[0]; only = args[1:]
    rejected = []
    tgt = re.compile(SCRIPTS[script])
    np = os.path.join(work, 'proper_names.txt')
    names = sorted({n for n in open(np, encoding='utf-8').read().split('\n') if len(n) > 3}, key=len, reverse=True) if os.path.exists(np) else []
    def names_in(s):
        return [n for n in names if n in s and re.search(r'(?<![A-Za-z])' + re.escape(n) + r'(?![A-Za-z])', s)]
    os.makedirs(os.path.join(work, 'flags'), exist_ok=True)
    total = 0
    for bf in sorted(glob.glob(os.path.join(work, 'batches', 'b*.json'))):
        b = os.path.basename(bf)[:-5]
        if only and b not in only: continue
        items = json.load(open(bf, encoding='utf-8'))
        op = os.path.join(work, 'out', b + '.json')
        if not os.path.exists(op): print(b, 'no output'); continue
        try: o = json.load(open(op, encoding='utf-8'))
        except Exception as e: print(b, 'BAD JSON', e); continue
        flags = {}
        by_tr = {}
        for it in items:
            th = o.get(it['key'])
            if isinstance(th, str) and len(th) > 15: by_tr.setdefault(th, set()).add(it['en'])
        cap = re.compile(r'(?<![A-Za-z])[A-Z][A-Za-z]{2,}(?:[ \'’-][A-Z][A-Za-z]+)*')
        for it in items:
            src, th = it['en'], o.get(it['key']); f = []
            if th is None: f.append('missing')
            else:
                if sorted(PH.findall(src)) != sorted(PH.findall(th)): f.append('placeholder')
                if sorted(NUM.findall(src)) != sorted(NUM.findall(th)): f.append('number')
                if script != 'any' and not tgt.search(th) and len(re.findall('[A-Za-z]{3,}', src)) > 1 \
                        and set(re.findall('[A-Za-z]+', src)) - set(' '.join(names_in(src)).split()):
                    f.append('not-translated')
                miss = [n for n in names_in(src) if n not in th]
                if miss: f.append('name:' + ','.join(miss[:4]))
                if len(th) > 2.5 * len(src) + 20: f.append('long')
                if script != 'latin':
                    low = src.lower()   # ignore case and plural endings: "beacon" -> "Beacon", "Berries" -> "Berry"
                    extra = [w for w in cap.findall(th) if w.lower()[:max(4, len(w) - 2)] not in low]
                    if extra: f.append('extra-name:' + ','.join(extra[:3]))
                if len(by_tr.get(th, ())) > 1: f.append('dup')
            if f: flags[it['key']] = f
        srcs = {it['en'] for it in items if len(it['en']) > 15}
        trs = {o.get(it['key']) for it in items if len(it['en']) > 15}
        variety = len(trs) / max(1, len(srcs))
        junk = sum(1 for v in flags.values() if any(x == 'dup' or x.startswith('extra-name') for x in v))
        if variety < min_variety or junk > max_junk * len(items):
            rejected.append(b)
            flags['__batch__'] = [f'REJECT variety={variety:.2f} junk={junk}/{len(items)}']
        json.dump(flags, open(os.path.join(work, 'flags', b + '.json'), 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
        kinds = {}
        for v in flags.values():
            for x in v: kinds[x.split(':')[0]] = kinds.get(x.split(':')[0], 0) + 1
        total += len(flags)
        print(b, len(items), 'flagged', len(flags), kinds, f'variety {variety:.2f}', 'REJECT' if b in rejected else '')
    print('total flagged keys:', total)
    if rejected:
        print('REJECTED (re-translate, do not review):', ' '.join(rejected)); sys.exit(2)

if __name__ == '__main__':
    main()
