#!/usr/bin/env python3
"""Open a built page as the site will show it, on a phone-width screen, and try everything a player touches.

    python3 pagetest.py SLUG [--shot]     (the page is taken from OUT/SLUG/page.html, given the Classical look, and served)

Checks: no page errors, no failed requests, no sideways scroll at 390 px, every bar drawn, Next and Back move the
cursor one onset, Play starts the sound (guitar recordings fetched and scheduled) and the cursor moves on with it.
"""
import argparse, functools, http.server, json, os, shutil, sys, threading, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..'))
SITE = '/home/claude/mutopia/site'
PORT = 8347


def serve():
    class Hd(http.server.SimpleHTTPRequestHandler):
        def log_message(self, *a): pass
    h = functools.partial(Hd, directory=SITE)
    class Q(http.server.ThreadingHTTPServer):
        def handle_error(self, *a): pass
    srv = Q(('127.0.0.1', PORT), h)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def test(slug, out='/home/claude/mutopia/out', shot=False):
    from playwright.sync_api import sync_playwright
    import classical
    html = classical.tab_look(open(os.path.join(out, slug, 'page.html'), encoding='utf-8').read())
    d = os.path.join(SITE, 'classical', slug); os.makedirs(d, exist_ok=True)
    open(os.path.join(d, 'index.html'), 'w', encoding='utf-8').write(html)
    res = {'slug': slug, 'errors': [], 'failed': []}
    with sync_playwright() as p:
        b = p.chromium.launch(args=['--autoplay-policy=no-user-gesture-required'])
        pg = b.new_page(viewport={'width': 390, 'height': 780})
        pg.on('pageerror', lambda e: res['errors'].append(str(e)))
        pg.on('console', lambda m: res['errors'].append(m.text) if m.type == 'error' else None)
        pg.on('requestfailed', lambda r: res['failed'].append(r.url))
        samples = []
        pg.on('response', lambda r: samples.append((r.url, r.status)) if '/assets/guitar/' in r.url else None)
        pg.goto('http://127.0.0.1:%d/classical/%s/' % (PORT, slug)); pg.wait_for_timeout(600)
        res['sideways'] = pg.evaluate('document.documentElement.scrollWidth - window.innerWidth')
        data = pg.evaluate('JSON.parse(document.getElementById("tab-data").textContent)')
        res['bars_drawn'] = pg.evaluate('document.querySelectorAll("#score text.bn").length')
        res['bars'] = len(data['bars']) - 1
        res['frets_drawn'] = pg.evaluate('document.querySelectorAll("#score g.fr").length')
        res['notes'] = len(data['notes'])
        res['diagrams'] = pg.evaluate('document.querySelectorAll("#score g.dg").length')
        now = lambda: pg.evaluate('(function(){var c=document.querySelector("#score rect.col.now"); return c? Array.prototype.indexOf.call(document.querySelectorAll("#score rect.col"), c) : -1;})()')
        pg.evaluate('localStorage.clear()'); pg.reload(); pg.wait_for_timeout(500)
        a0 = now(); pg.click('#next'); pg.wait_for_timeout(120); a1 = now(); pg.click('#next'); pg.wait_for_timeout(120); a2 = now()
        pg.click('#back'); pg.wait_for_timeout(120); a3 = now()
        res['step'] = [a0, a1, a2, a3]; res['step_ok'] = (a1 == a0 + 1 and a2 == a0 + 2 and a3 == a0 + 1)
        pg.click('#start'); pg.wait_for_timeout(100)
        pg.click('#speeds button[data-v="1"]')
        pg.click('#play'); pg.wait_for_timeout(4000)
        res['play_cursor'] = now(); res['where'] = pg.inner_text('#where')
        res['play_label'] = pg.get_attribute('#play', 'aria-label')
        pg.click('#play'); pg.wait_for_timeout(200)
        res['pause_label'] = pg.get_attribute('#play', 'aria-label')
        res['samples_ok'] = sum(1 for u, s in samples if s == 200 and u.endswith('.mp3')); res['samples_bad'] = [u for u, s in samples if s != 200]
        res['play_ok'] = res['play_cursor'] > 2 and res['play_label'] == 'Pause' and res['pause_label'] == 'Play' and res['samples_ok'] > 0 and not res['samples_bad']
        if shot:
            pg.click('#start'); pg.wait_for_timeout(200)
            pg.screenshot(path=os.path.join(out, slug, 'shot.png'))
            pg.click('#next'); pg.click('#next'); pg.wait_for_timeout(300)
            pg.screenshot(path=os.path.join(out, slug, 'shot-full.png'), full_page=True)
        b.close()
    res['ok'] = (not res['errors'] and not res['failed'] and res['sideways'] <= 0 and res['bars_drawn'] == res['bars']
                 and res['frets_drawn'] >= res['notes'] and res['step_ok'] and res['play_ok'])
    return res


if __name__ == '__main__':
    ap = argparse.ArgumentParser(); ap.add_argument('slug', nargs='+'); ap.add_argument('--shot', action='store_true'); a = ap.parse_args()
    srv = serve()
    for s in a.slug:
        r = test(s, shot=a.shot)
        json.dump(r, open(os.path.join('/home/claude/mutopia/out', s, 'pagetest.json'), 'w'), indent=1)
        print(json.dumps(r))
    srv.shutdown()
