"""Live dashboard for a translation run.

usage: python dashboard.py WORKDIR [--title "My game -> Thai"] [--host 127.0.0.1] [--port 8790]
       (env HOST / PORT also work; --host 0.0.0.0 lets other devices on the LAN open it)
Reads WORKDIR/batches, WORKDIR/out, WORKDIR/flags and WORKDIR/runs.json (written by runstate.py).
"""
import json, os, re, sys, time, glob, argparse
from http.server import ThreadingHTTPServer, BaseHTTPRequestHandler

ap = argparse.ArgumentParser()
ap.add_argument('work'); ap.add_argument('--title', default='Translation crew')
ap.add_argument('--host', default=os.environ.get('HOST', '127.0.0.1'))
ap.add_argument('--port', type=int, default=int(os.environ.get('PORT', 8790)))
A = ap.parse_args()
WORK = os.path.abspath(A.work)
PAGE = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'dashboard.html')
PH = re.compile(r'%(?:\d+\$)?[sdf%]|\{[A-Za-z0-9_.:]*\}|§.|\\n')

def status():
    runs = {}
    p = os.path.join(WORK, 'runs.json')
    if os.path.exists(p):
        try: runs = json.load(open(p, encoding='utf-8'))
        except Exception: pass
    out = []
    for bf in sorted(glob.glob(os.path.join(WORK, 'batches', 'b*.json'))):
        b = os.path.basename(bf)[:-5]
        items = json.load(open(bf, encoding='utf-8')); total = len(items)
        of = os.path.join(WORK, 'out', b + '.json'); ff = os.path.join(WORK, 'flags', b + '.json')
        done = 0; errs = {}; samples = []; mtime = None
        if os.path.exists(of):
            mtime = os.path.getmtime(of)
            try:
                o = json.load(open(of, encoding='utf-8'))
                done = sum(1 for it in items if it['key'] in o)
                if os.path.exists(ff) and os.path.getmtime(ff) >= mtime - 1:
                    for v in json.load(open(ff, encoding='utf-8')).values():
                        for x in v: x = x.split(':')[0]; errs[x] = errs.get(x, 0) + 1
                else:
                    for it in items:
                        t = o.get(it['key'])
                        if t is not None and sorted(PH.findall(it['en'])) != sorted(PH.findall(t)):
                            errs['placeholder'] = errs.get('placeholder', 0) + 1
                for it in items[:: max(1, total // 3)][:3]:
                    if it['key'] in o: samples.append({'en': it['en'][:120], 'th': o[it['key']][:120]})
            except Exception:
                errs['bad-json'] = 1
        r = runs.get(b, {})
        out.append({'batch': b, 'total': total, 'done': done, 'errors': errs, 'agent': r.get('agent', ''),
                    'state': r.get('state') or ('written' if done else 'queued'), 'start': r.get('start'),
                    'end': r.get('end') or (mtime if r.get('state') not in ('running',) else None),
                    'note': r.get('note', ''), 'samples': samples, 'first_key': items[0]['key'] if items else ''})
    return {'now': time.time(), 'title': A.title, 'batches': out}

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path.startswith('/status'):
            body = json.dumps(status(), ensure_ascii=False).encode(); ct = 'application/json; charset=utf-8'
        else:
            body = open(PAGE, encoding='utf-8').read().encode(); ct = 'text/html; charset=utf-8'
        self.send_response(200); self.send_header('Content-Type', ct); self.send_header('Cache-Control', 'no-store')
        self.end_headers(); self.wfile.write(body)

class Server(ThreadingHTTPServer):
    # Windows lets two processes bind one port when SO_REUSEADDR is set; refuse a busy port instead.
    allow_reuse_address = False
    def server_bind(self):
        import socket
        if hasattr(socket, 'SO_EXCLUSIVEADDRUSE'):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()

if __name__ == '__main__':
    try:
        srv = Server((A.host, A.port), H)
    except OSError as e:
        sys.exit(f'port {A.port} is busy ({e}); pick another with --port')
    print(f'dashboard: http://{"localhost" if A.host in ("127.0.0.1", "0.0.0.0") else A.host}:{A.port}  (work {WORK})', flush=True)
    srv.serve_forever()
