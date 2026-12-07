"""Record batch state for the dashboard.

usage: python runstate.py WORKDIR <queued|running|review|done|failed> <agent-label|-> bNN [bNN ...]
       agent label "H" gives H1, H2, ... in order; "-" keeps the current label. NOTE env sets a note.
"""
import json, sys, time, os
work, state, agent, bs = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4:]
p = os.path.join(work, 'runs.json')
runs = json.load(open(p, encoding='utf-8')) if os.path.exists(p) else {}
for i, b in enumerate(bs):
    r = runs.setdefault(b, {})
    if state == 'running': r.update(start=time.time(), end=None)
    if state in ('review', 'done', 'failed') and not r.get('end'): r['end'] = time.time()
    r['state'] = state
    if agent != '-': r['agent'] = f'{agent}{i + 1}' if len(bs) > 1 else agent
    if os.environ.get('NOTE') is not None: r['note'] = os.environ['NOTE']
json.dump(runs, open(p, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
