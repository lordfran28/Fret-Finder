#!/usr/bin/env python3
"""A look at every song page the way the owner uses it (28 December 2026, after "there's no 6 string version of God Only
Knows, how did this not show up in your review?"). It checks what is missing as well as what is broken.

    python3 tests/review.py            what each song lacks (no browser)
    python3 tests/review.py --play     also opens and plays every song page from the middle of its track

--play serves the site itself, with a server that can seek inside a track (python's own can't: a page then looks as if it
didn't follow, because it is still in the silence before bar 1)."""
import glob, http.server, json, os, re, sys, threading
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def data(p):
    h = open(p, encoding='utf-8').read(); k = h.find('const DATA = ')
    return (json.JSONDecoder().raw_decode(h[k + 13:])[0] if k >= 0 else None), h


def missing():
    bad = 0
    for d in sorted(glob.glob(ROOT + '/songs/*/')):
        s = os.path.basename(d[:-1]); six = d + 'index.html'; eight = d + 'eight.html'
        if not os.path.exists(six): print(s, 'has no page'); bad += 1; continue
        for p, n in ((six, 6), (eight, 8)):
            if not os.path.exists(p): continue
            try: D, h = data(p)
            except ValueError: continue
            if not D: continue
            w = {len(i[2]) for t in D['tracks'] for b in t['bars'] for i in b.get('items', []) if i[0] == 'K'}
            if w and w != {n}: print(s, os.path.basename(p), 'has grips for', sorted(w), 'strings, not', n); bad += 1
            for f in {v[1] for t in D['tracks'] for v in t.get('versions', [])}:
                if not os.path.exists(d + f): print(s, 'names a track that is not there:', f); bad += 1
    return bad


class H(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *a): super().__init__(*a, directory=ROOT)
    def log_message(self, *a): pass
    def do_GET(self):
        r, p = self.headers.get('Range'), self.translate_path(self.path)
        if not r or not os.path.isfile(p): return super().do_GET()
        n = os.path.getsize(p); m = re.match(r'bytes=(\d*)-(\d*)', r); a = int(m[1] or 0); b = min(int(m[2]) if m[2] else n - 1, n - 1)
        self.send_response(206)
        for k, v in (('Content-Type', self.guess_type(p)), ('Accept-Ranges', 'bytes'), ('Content-Range', f'bytes {a}-{b}/{n}'), ('Content-Length', str(b - a + 1))): self.send_header(k, v)
        self.end_headers()
        with open(p, 'rb') as f:
            f.seek(a)
            try: self.wfile.write(f.read(b - a + 1))
            except OSError: pass


JS = '''async()=>{const t=document.body.innerText,a=document.querySelector("audio[id^=ta-]")||document.querySelector("audio");
 const w=/undefined|NaN/.test(t); if(!a)return {w,none:1}; a.muted=true;a.currentTime=Math.min(70,(a.duration||100)/2);await a.play();
 await new Promise(r=>setTimeout(r,2600));const e=document.querySelector(".fbar.now,.ptb.now,.bar.now");
 return {w,top:e?Math.round(e.getBoundingClientRect().top):null,wide:document.documentElement.scrollWidth}}'''


def play():
    from playwright.sync_api import sync_playwright
    sv = http.server.ThreadingHTTPServer(('127.0.0.1', 0), H); threading.Thread(target=sv.serve_forever, daemon=True).start(); bad = 0
    P = sorted(glob.glob(ROOT + '/songs/*/index.html') + glob.glob(ROOT + '/songs/*/eight.html'))
    with sync_playwright() as p:
        b = None
        for n, f in enumerate(P):
            if n % 30 == 0:
                if b: b.close()
                b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
            pg = b.new_page(viewport={'width': 390, 'height': 780}); er = []; u = os.path.relpath(f, ROOT)
            pg.on('pageerror', lambda e: er.append(str(e)[:90])); pg.on('response', lambda r: er.append(f'{r.status} {r.url[-60:]}') if r.status >= 400 else None)
            try:
                pg.goto(f'http://127.0.0.1:{sv.server_port}/{u}'); pg.wait_for_timeout(700); r = pg.evaluate(JS)
                if er or r['w'] or (not r.get('none') and (r['top'] is None or not 0 <= r['top'] <= 300 or r['wide'] > 391)): print(u, r, er[:3], flush=True); bad += 1
            except Exception as e: print(u, str(e)[:120], flush=True); bad += 1
            pg.close()
        b.close()
    return bad


if __name__ == '__main__':
    n = missing() + (play() if '--play' in sys.argv else 0)
    print('all well' if not n else f'{n} to look at'); sys.exit(bool(n))
