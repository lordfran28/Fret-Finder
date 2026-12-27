#!/usr/bin/env python3
"""The page sweep: every song and study page at 390 px, without a key, in headless Chromium.

  python3 -m http.server 8231 --bind 127.0.0.1      (from the repository's top folder)
  python3 tools/review/sweep.py 8231 [--only TEXT] [--out FILE] [--speed]

For each page: script errors, local files that don't load, sideways scroll, the track's length,
bars and diagrams drawn, the arrows under the first ten chord diagrams and the first five runs
(every option stepped through, a diagram drawn each time), the tab view, the 8-strings checkbox
there and back, and text that can't be read in the dark theme.
--speed opens each page once more on a slowed processor (4x, about a mid-range phone) and times
it: first diagrams, arrows in place, and how long the page kept the processor busy.
One browser, one page at a time."""
import argparse, json, os, re, sys, time
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))

INIT = r"""
(() => {
  const T = window.__sw = { dg: null, ffg: null, long: 0, longN: 0, last: 0 };
  try { new PerformanceObserver(l => { for (const e of l.getEntries()) { T.long += e.duration; T.longN++; T.lastLong = e.startTime + e.duration; } }).observe({ entryTypes: ['longtask'] }); } catch (e) {}
  const look = () => {
    if (T.dg === null && document.querySelector('svg.dg, svg')) T.dg = performance.now();
    if (T.ffg === null && document.querySelector('.ffg')) T.ffg = performance.now();
    T.last = performance.now();
  };
  new MutationObserver(look).observe(document, { childList: true, subtree: true });
})();
"""

# once per visit, so that unticking the box still leads back to six strings
EIGHT = "try{if(!sessionStorage.getItem('sw8')){sessionStorage.setItem('sw8','1');localStorage.setItem('ff.eight','1')}}catch(e){}"

INFO = r"""
() => {
  const vis = e => e && e.getClientRects().length > 0;
  const wideEls = [];
  const W = innerWidth;
  if (document.documentElement.scrollWidth > W + 1) {
    for (const e of document.querySelectorAll('body *')) {
      const r = e.getBoundingClientRect();
      if (r.width && r.right > W + 1 && wideEls.length < 6) {
        // skip what sits inside its own sideways scroller
        let p = e.parentElement, inside = false;
        while (p && p !== document.body) { const o = getComputedStyle(p).overflowX; if (o === 'auto' || o === 'scroll' || o === 'hidden') { inside = true; break; } p = p.parentElement; }
        if (!inside) wideEls.push(e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (typeof e.className === 'string' && e.className ? '.' + e.className.trim().split(/\s+/).join('.') : '') + ' ' + Math.round(r.right));
      }
    }
  }
  return {
    width: document.documentElement.scrollWidth, wideEls,
    dg: document.querySelectorAll('svg.dg').length,
    svg: [...document.querySelectorAll('svg')].filter(s => s.childElementCount >= 4 && vis(s)).length,
    bars: document.querySelectorAll('.fbar').length,
    steps: document.querySelectorAll('.step').length,
    chordSteps: [...document.querySelectorAll('.step:not(.is-run)')].filter(s => s.querySelector(':scope > svg.dg')).length,
    runSteps: document.querySelectorAll('.step.is-run').length,
    ffg: document.querySelectorAll('.ffg').length,
    tabBox: document.querySelectorAll('.st-sw input').length,
    gripsJs: !!document.querySelector('script[src*="grips.js"]'),
    eightBox: document.querySelectorAll('.ff-eight input').length,
    speedRow: document.querySelectorAll('.sp-ctl').length,
    back: document.querySelectorAll('header.ff-shelf a').length,
    text: document.body.innerText.length,
    audio: [...document.querySelectorAll('audio')].map(a => ({ src: decodeURIComponent((a.currentSrc || a.src || '').split('/').pop()), dur: isFinite(a.duration) ? Math.round(a.duration * 10) / 10 : null, err: a.error ? a.error.code : 0, rs: a.readyState })),
    dom: document.querySelectorAll('*').length,
    eightMeta: (document.querySelector('meta[name="ff-eight"]') || {}).content || null,
    sixMeta: (document.querySelector('meta[name="ff-six"]') || {}).content || null,
    lockedCopy: (document.querySelector('meta[name="ff-locked-copy"]') || {}).content || null,
    t: window.__sw
  };
}
"""

# step through every option of the first chord diagrams and runs; return what went wrong
ARROWS = r"""
async ([nChord, nRun]) => {
  const sleep = ms => new Promise(r => setTimeout(r, ms));
  const out = { chords: 0, runs: 0, options: 0, runOptions: 0, bad: [], counts: [], runCounts: [], noArrows: 0, runNoArrows: 0, runHidden: 0 };
  const drawn = st => { const s = st.querySelector(':scope > svg.dg'); if (!s) return 'no diagram'; if (!s.querySelector('circle, rect, text')) return 'empty diagram'; const r = s.getBoundingClientRect(); if (st.getClientRects().length && (r.width < 20 || r.height < 20)) return 'diagram has no size'; return ''; };
  const walk = async (st, kind) => {
    const box = st.querySelector(':scope > .ffg') || st.querySelector('.ffg');
    if (!box) { kind === 'run' ? out.runNoArrows++ : out.noArrows++; return; }
    if (getComputedStyle(box).display === 'none') { out.runHidden++; return; }
    const [prev, next] = box.querySelectorAll('button'), num = box.querySelector('.ffg-n');
    const where = (st.getAttribute('data-mark') || '?') + ' ' + ((st.querySelector('.sn') || {}).textContent || kind);
    const svg0 = st.querySelector(':scope > svg.dg'), html0 = svg0.outerHTML;
    st.scrollIntoView({ block: 'center' }); await sleep(30);
    next.click();
    if (getComputedStyle(box).display === 'none') { out.runHidden++; return; }
    let m = /^(\d+)\/(\d+)$/.exec(num.textContent.trim());
    if (!m) { out.bad.push(where + ': counter reads "' + num.textContent + '"'); return; }
    const n = +m[2]; (kind === 'run' ? out.runCounts : out.counts).push(n);
    const seen = {};
    for (let k = 1; k <= n; k++) {           // we are at option k+1 (1-based), the last click wraps to 1
      const e = drawn(st); if (e) out.bad.push(where + ' option ' + (k % n + 1) + '/' + n + ': ' + e);
      const lab = (st.querySelector(':scope > svg.dg').getAttribute('aria-label') || '') + '|' + [...st.querySelectorAll(':scope > svg.dg circle')].map(c => c.getAttribute('cx') + ',' + c.getAttribute('cy')).join(' ') + '|' + ((st.querySelector(':scope > svg.dg text.fno') || {}).textContent || '');
      if (k < n) { if (seen[lab]) out.bad.push(where + ' option ' + (k + 1) + '/' + n + ': same drawing as option ' + seen[lab]); seen[lab] = k + 1; }
      const want = (k % n + 1) + '/' + n;
      if (num.textContent.trim() !== want) out.bad.push(where + ': counter "' + num.textContent + '" where ' + want + ' was expected');
      kind === 'run' ? out.runOptions++ : out.options++;
      if (k < n) next.click();
    }
    if (st.querySelector(':scope > svg.dg') !== svg0) out.bad.push(where + ': not back at the page\'s own diagram after going round');
    else if (svg0.outerHTML !== html0) out.bad.push(where + ': the page\'s own diagram changed after going round');
    prev.click(); const e2 = drawn(st); if (e2) out.bad.push(where + ' back arrow: ' + e2); next.click();
    if (st.classList.contains('ff-alt')) out.bad.push(where + ': still marked as changed after returning');
    kind === 'run' ? out.runs++ : out.chords++;
  };
  const chords = [...document.querySelectorAll('.step:not(.is-run)')].filter(s => s.querySelector(':scope > svg.dg') && s.getClientRects().length).slice(0, nChord);
  for (const s of chords) await walk(s, 'chord');
  const runs = [...document.querySelectorAll('.step.is-run')].filter(s => s.querySelector(':scope > svg.dg') && s.getClientRects().length).slice(0, nRun);
  // a run's list is only worked out once it is near the screen
  for (const s of runs) { s.scrollIntoView({ block: 'center' }); await sleep(120); await walk(s, 'run'); }
  return out;
}
"""

# text that can't be read: its colour against what is behind it
CONTRAST = r"""
() => {
  const parse = c => { const m = /rgba?\(([^)]+)\)/.exec(c); if (!m) return null; const p = m[1].split(/[, /]+/).map(parseFloat); return [p[0], p[1], p[2], p.length > 3 && !isNaN(p[3]) ? p[3] : 1]; };
  const lum = c => { const f = v => { v /= 255; return v <= .03928 ? v / 12.92 : Math.pow((v + .055) / 1.055, 2.4); }; return .2126 * f(c[0]) + .7152 * f(c[1]) + .0722 * f(c[2]); };
  const over = (top, under) => [0, 1, 2].map(i => top[i] * top[3] + under[i] * (1 - top[3])).concat(1);
  const pageBg = parse(getComputedStyle(document.documentElement).backgroundColor) || [255, 255, 255, 1];
  const bgOf = el => {
    const stack = []; let img = false;
    for (let e = el; e && e.nodeType === 1; e = e.parentElement) { const s = getComputedStyle(e); const c = parse(s.backgroundColor); if (s.backgroundImage && s.backgroundImage !== 'none' && e !== document.documentElement) img = true; if (c && c[3] > 0) { stack.push(c); if (c[3] >= 1) break; } }
    let base = pageBg[3] >= 1 ? pageBg : [255, 255, 255, 1];
    for (let i = stack.length - 1; i >= 0; i--) base = over(stack[i], base);
    return { c: base, img };
  };
  const out = {}; let n = 0;
  const sel = e => e.tagName.toLowerCase() + (typeof e.className === 'string' && e.className.trim() ? '.' + e.className.trim().split(/\s+/).slice(0, 2).join('.') : e.className && e.className.baseVal ? '.' + e.className.baseVal.trim().split(/\s+/).slice(0, 2).join('.') : '');
  for (const e of document.querySelectorAll('body *')) {
    if (!e.getClientRects().length) continue;
    const svgText = e instanceof SVGTextElement || e instanceof SVGTSpanElement;
    if (!(e.textContent || '').trim()) continue;
    if (!svgText && ![...e.childNodes].some(t => t.nodeType === 3 && t.textContent.trim())) continue;
    if (e instanceof SVGElement && !svgText) continue;
    const s = getComputedStyle(e); if (s.visibility === 'hidden' || +s.opacity === 0) continue;
    let fg = parse(svgText ? s.fill : s.color); if (!fg || fg[3] === 0) continue;
    let b;
    if (svgText) {
      // a letter inside a dot sits on the dot, not on the page
      b = bgOf(e.closest('svg').parentElement || e);
      const bb = e.getBBox ? e.getBBox() : null, svg = e.ownerSVGElement;
      if (bb && svg) for (const c of svg.querySelectorAll('circle, rect')) {
        const cb = c.getBBox(), cx = bb.x + bb.width / 2, cy = bb.y + bb.height / 2;
        if (cx >= cb.x && cx <= cb.x + cb.width && cy >= cb.y && cy <= cb.y + cb.height) { const f = parse(getComputedStyle(c).fill); if (f && f[3] > 0 && c.compareDocumentPosition(e) & Node.DOCUMENT_POSITION_FOLLOWING) b = { c: over(f, b.c), img: b.img }; }
      }
    } else b = bgOf(e);
    if (b.img) continue;
    fg = over(fg, b.c);
    const a = lum(fg), bl = lum(b.c), ratio = (Math.max(a, bl) + .05) / (Math.min(a, bl) + .05);
    n++;
    if (ratio < 2.2) { const k = sel(e); (out[k] = out[k] || { n: 0, ratio: Math.round(ratio * 100) / 100, fg: fg.slice(0, 3).map(Math.round).join(','), bg: b.c.slice(0, 3).map(Math.round).join(','), eg: (e.textContent || '').trim().slice(0, 30) }).n++; }
  }
  return { checked: n, low: out };
}
"""


def pages(only):
    out = []
    for kind, top in (("song", "songs"), ("study", "studies")):
        for d in sorted(os.listdir(os.path.join(ROOT, top))):
            f = os.path.join(ROOT, top, d)
            if not os.path.isdir(f):
                continue
            names = [n for n in ("index.html", "eight.html") if os.path.exists(os.path.join(f, n))]
            names += sorted(n for n in os.listdir(f) if n.endswith(".html") and n not in names)
            for name in names:
                # a stub for a locked file has nothing to show without the key
                if "ff-locked-file" in open(os.path.join(f, name), encoding="utf-8", errors="replace").read(3000):
                    continue
                out.append((kind, "%s/%s/%s" % (top, d, name)))
    if only:
        out = [p for p in out if any(o in p[1] for o in only.split(","))]
    return out


def watch(page, base, rec):
    page.on("pageerror", lambda e: rec["errors"].append(str(e)[:300]))
    page.on("console", lambda m: rec["console"].append(m.text[:300]) if m.type == "error" and "Failed to load resource" not in m.text else None)
    page.on("response", lambda r: rec["missing"].append("%d %s" % (r.status, r.url[len(base):])) if r.status >= 400 and r.url.startswith(base) else None)
    page.on("requestfailed", lambda r: rec["missing"].append("failed %s (%s)" % (r.url[len(base):], r.failure)) if r.url.startswith(base) and "ERR_ABORTED" not in (r.failure or "") else None)


def moved(page, was, limit=8000):
    t0 = time.time()
    while page.url.split("#")[0] == was.split("#")[0]:
        if (time.time() - t0) * 1000 > limit:
            raise Exception("the page did not change (still %s)" % page.url.split("/")[-1])
        page.wait_for_timeout(100)
    page.wait_for_load_state("load")


def settle(page, need_arrows=True, limit=12000):
    """wait for diagrams, then for the arrows (grips.js sets runs up 0.9 s after the chords)"""
    t0 = time.time()
    while (time.time() - t0) * 1000 < limit:
        st = page.evaluate("() => ({dg: document.querySelectorAll('svg.dg').length, ffg: document.querySelectorAll('.ffg').length, grips: !!document.querySelector('script[src*=\"grips.js\"]'), quiet: performance.now() - (window.__sw ? window.__sw.last : 0)})")
        if st["quiet"] > 1300 and (st["dg"] == 0 or not st["grips"] or st["ffg"] or not need_arrows or (time.time() - t0) > 7):
            return
        page.wait_for_timeout(200)


def one(browser, base, kind, path, speed):
    rec = {"kind": kind, "page": path, "errors": [], "console": [], "missing": []}
    url = base + path
    # the 8-strings choice is kept on the device: an eight.html opened without it goes straight back to six strings
    eight = path.endswith("eight.html")
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, has_touch=True, is_mobile=True, service_workers="block")
    ctx.route(lambda u: not u.startswith(base), lambda r: r.abort())
    ctx.add_init_script(INIT)
    if eight:
        ctx.add_init_script(EIGHT)
    page = ctx.new_page()
    watch(page, base, rec)
    try:
        page.goto(url, wait_until="load", timeout=45000)
        settle(page)
        rec["url"] = page.url[len(base):]
        # the track: metadata is enough to know it plays
        page.evaluate("() => { for (const a of document.querySelectorAll('audio')) { try { if (a.readyState < 1) { a.preload = 'metadata'; a.load(); } } catch (e) {} } }")
        for _ in range(25):
            if page.evaluate("() => [...document.querySelectorAll('audio')].every(a => a.readyState >= 1 || a.error || !(a.currentSrc || a.src))"):
                break
            page.wait_for_timeout(200)
        rec.update(page.evaluate(INFO))
        # one real tap on the first arrow, to know a finger reaches it
        if rec["ffg"]:
            try:
                b = page.locator(".step:not(.is-run) > .ffg button").nth(1)
                b.scroll_into_view_if_needed(timeout=3000)
                b.click(timeout=3000)
                rec["tap"] = page.locator(".step:not(.is-run) .ffg-n").first.inner_text()
                page.locator(".step:not(.is-run) > .ffg button").first.click(timeout=3000)
            except Exception as e:
                rec["tap"] = "FAILED " + str(e)[:160]
            rec["arrows"] = page.evaluate(ARROWS, [10, 5])
        # the tab view
        if rec["tabBox"]:
            tab = {}
            try:
                box = page.locator(".st-sw input").first
                box.scroll_into_view_if_needed(timeout=3000)
                box.click(timeout=3000)
                page.wait_for_timeout(700)
                tab = page.evaluate("""() => { const w = document.querySelector('.st-wrap'), b = w && w.querySelector('.st-body');
                    return { open: !!w && !w.hidden, cols: b ? b.querySelectorAll('.st-c').length : 0, rows: b ? b.querySelectorAll('.st-fr').length : 0, dgs: b ? b.querySelectorAll('.st-dg').length : 0,
                             width: document.documentElement.scrollWidth, at: (w && w.querySelector('.st-at') || {}).textContent || '', btns: w ? [...w.querySelectorAll('.st-ctl button')].map(x => x.textContent.trim()).join('|') : '' }; }""")
                # Next three times, Back once
                page.evaluate("""() => { const bs = [...document.querySelectorAll('.st-ctl button')]; const nx = bs.find(b => /next/i.test(b.textContent + (b.getAttribute('aria-label') || ''))), bk = bs.find(b => /back/i.test(b.textContent + (b.getAttribute('aria-label') || '')));
                    if (nx) { nx.click(); nx.click(); nx.click(); } if (bk) bk.click(); }""")
                page.wait_for_timeout(200)
                tab["at2"] = page.evaluate("() => (document.querySelector('.st-wrap .st-at') || {}).textContent || ''")
                box.click(timeout=3000)
                page.wait_for_timeout(300)
                tab["closed"] = page.evaluate("() => { const w = document.querySelector('.st-wrap'); return !!w && w.hidden && document.querySelectorAll('.fbar').length > 0 && [...document.querySelectorAll('.fbar')].some(f => f.getClientRects().length); }")
            except Exception as e:
                tab["fail"] = str(e)[:200]
            rec["tab"] = tab
        # 8 strings there and back
        if rec["eightBox"] and (rec["eightMeta"] or rec["sixMeta"]):
            e8 = {}
            try:
                here = page.url
                page.locator(".ff-eight input").first.click(timeout=3000)
                moved(page, here)
                settle(page, need_arrows=False, limit=6000)
                e8["there"] = page.url[len(base):]
                e8["dg"] = page.evaluate("() => document.querySelectorAll('svg').length")
                e8["checked"] = page.evaluate("() => { const b = document.querySelector('.ff-eight input'); return b ? b.checked : null; }")
                there = page.url
                page.locator(".ff-eight input").first.click(timeout=3000)
                moved(page, there)
                settle(page, need_arrows=False, limit=6000)
                e8["back"] = page.url[len(base):]
                e8["ok"] = same_page(e8["back"], path) and not same_page(e8["there"], path)
            except Exception as e:
                e8["fail"] = str(e)[:200]
            rec["eight"] = e8
        elif rec["eightBox"]:
            rec["eight"] = {"none": True}
    except Exception as e:
        rec["errors"].append("LOAD " + str(e)[:200])
    ctx.close()

    # dark theme
    ctx = browser.new_context(viewport={"width": 390, "height": 844}, color_scheme="dark", service_workers="block")
    ctx.route(lambda u: not u.startswith(base), lambda r: r.abort())
    ctx.add_init_script(INIT)
    if eight:
        ctx.add_init_script(EIGHT)
    page = ctx.new_page()
    derr = []
    page.on("pageerror", lambda e: derr.append(str(e)[:200]))
    try:
        page.goto(url, wait_until="load", timeout=45000)
        settle(page, need_arrows=False, limit=7000)
        rec["dark"] = page.evaluate(CONTRAST)
        if rec.get("tabBox"):
            page.evaluate("() => { const b = document.querySelector('.st-sw input'); if (b) b.click(); }")
            page.wait_for_timeout(500)
            rec["darkTab"] = page.evaluate(CONTRAST)["low"]
    except Exception as e:
        rec["dark"] = {"fail": str(e)[:200]}
    ctx.close()

    if speed:
        ctx = browser.new_context(viewport={"width": 390, "height": 844}, device_scale_factor=2, is_mobile=True, has_touch=True, service_workers="block")
        ctx.route(lambda u: not u.startswith(base), lambda r: r.abort())
        ctx.add_init_script(INIT)
        if eight:
            ctx.add_init_script(EIGHT)
        page = ctx.new_page()
        cdp = ctx.new_cdp_session(page)
        cdp.send("Emulation.setCPUThrottlingRate", {"rate": 4})
        try:
            page.goto(url, wait_until="load", timeout=90000)
            settle(page, limit=30000)
            page.wait_for_timeout(1500)
            rec["speed"] = page.evaluate("""() => { const n = performance.getEntriesByType('navigation')[0] || {}; const t = window.__sw;
                return { html: n.responseEnd, dcl: n.domContentLoadedEventEnd, load: n.loadEventEnd, dg: t.dg, ffg: t.ffg, busy: Math.round(t.long), tasks: t.longN, lastBusy: t.lastLong || 0,
                         bytes: n.decodedBodySize, dom: document.querySelectorAll('*').length, heap: performance.memory ? Math.round(performance.memory.usedJSHeapSize / 1e6) : null }; }""")
        except Exception as e:
            rec["speed"] = {"fail": str(e)[:200]}
        ctx.close()
    return rec


def same_page(a, b):
    """songs/x/ and songs/x/index.html are one page"""
    f = lambda u: re.sub(r"/(\./)?(index\.html)?$", "/", u.split("#")[0].split("?")[0])
    return f(a) == f(b)


def trouble(r):
    t = []
    if r["errors"]: t.append("errors: " + " | ".join(sorted(set(r["errors"]))[:4]))
    if r["console"]: t.append("console: " + " | ".join(sorted(set(r["console"]))[:4]))
    if r["missing"]: t.append("missing: " + " | ".join(sorted(set(r["missing"]))[:6]))
    if r.get("width", 390) > 391: t.append("sideways scroll %d (%s)" % (r["width"], "; ".join(r.get("wideEls", [])[:3])))
    for a in r.get("audio", []):
        if a["src"] and not a["dur"]: t.append("track without a length: " + a["src"])
    if not r.get("audio") and r["kind"] == "song": t.append("no track")
    if "dg" in r and not r["dg"] and not r.get("svg"): t.append("no diagrams")
    if r.get("chordSteps") and r.get("gripsJs") and not r.get("ffg"): t.append("no arrows")
    a = r.get("arrows")
    if a:
        if a["bad"]: t.append("arrows: " + " | ".join(a["bad"][:5]) + (" (+%d)" % (len(a["bad"]) - 5) if len(a["bad"]) > 5 else ""))
        if a["noArrows"]: t.append("%d chord diagrams without arrows" % a["noArrows"])
        if a["runNoArrows"]: t.append("%d runs without arrows" % a["runNoArrows"])
    if str(r.get("tap", "")).startswith("FAILED"): t.append("tap on arrow: " + r["tap"])
    tb = r.get("tab")
    if tb is not None:
        if tb.get("fail"): t.append("tab: " + tb["fail"])
        elif not tb.get("open") or not tb.get("cols"): t.append("tab view did not open (%s)" % json.dumps(tb))
        elif tb.get("width", 390) > 391: t.append("tab view scrolls sideways %d" % tb["width"])
        elif not tb.get("closed"): t.append("tab view did not close")
    e = r.get("eight")
    if e and e.get("fail"): t.append("8 strings: " + e["fail"])
    elif e and not e.get("none") and (not e.get("dg") or not e.get("ok")): t.append("8 strings: " + json.dumps(e))
    d = r.get("dark") or {}
    if d.get("fail"): t.append("dark: " + d["fail"])
    low = dict(d.get("low") or {}); low.update(r.get("darkTab") or {})
    if low: t.append("dark, hard to read: " + "; ".join("%s x%d %s on %s (%.2f) \"%s\"" % (k, v["n"], v["fg"], v["bg"], v["ratio"], v["eg"]) for k, v in list(low.items())[:6]))
    return t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("port"); ap.add_argument("--only"); ap.add_argument("--out", default="/tmp/sweep/sweep.json"); ap.add_argument("--speed", action="store_true"); ap.add_argument("--resume", action="store_true"); ap.add_argument("--batch", type=int, default=0)
    a = ap.parse_args()
    base = "http://127.0.0.1:%s/" % a.port
    todo = pages(a.only)
    os.makedirs(os.path.dirname(a.out), exist_ok=True)
    out, again = [], set()
    if a.resume and os.path.exists(a.out):
        out = json.load(open(a.out))
        # a page whose browser died is opened once more
        crashed = lambda r: r.get("tries", 1) < 2 and any("crashed" in x or x.startswith("SWEEP") for x in r["errors"] + [json.dumps(r.get("eight") or {}), json.dumps(r.get("dark") or {})[:300], json.dumps(r.get("speed") or {})])
        again = set(r["page"] for r in out if crashed(r))
        out = [r for r in out if r["page"] not in again]
        done = set(r["page"] for r in out)
        todo = [t for t in todo if t[1] not in done]
    # a browser that dies mid-page (the machine short of memory) must not leave the sweep waiting for ever:
    # the sweep stops, and --resume takes it up at the next page
    import signal
    def stuck(*_):
        print("stuck: stopping, run again with --resume", flush=True); os._exit(3)
    signal.signal(signal.SIGALRM, stuck)
    left = len(todo)
    if a.batch:
        todo = todo[:a.batch]
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
        for i, (kind, path) in enumerate(todo):
            if i and i % 25 == 0:     # a fresh browser now and then keeps memory flat
                b.close(); b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            signal.alarm(240)
            try:
                r = one(b, base, kind, path, a.speed)
            except Exception as e:
                r = {"kind": kind, "page": path, "errors": ["SWEEP " + str(e)[:300]], "console": [], "missing": []}
                try: b.close()
                except Exception: pass
                b = p.chromium.launch(args=["--autoplay-policy=no-user-gesture-required"])
            if path in again:
                r["tries"] = 2
            r["trouble"] = trouble(r)
            out.append(r)
            print("%3d %s %s" % (len(out), path, ("  !! " + " || ".join(r["trouble"])) if r["trouble"] else "ok"), flush=True)
            json.dump(out, open(a.out, "w"), ensure_ascii=False, indent=1)
        signal.alarm(0)
        b.close()
    bad = [r for r in out if r["trouble"]]
    print("pages %d, with trouble %d, still to open %d" % (len(out), len(bad), left - len(todo)))
    sys.exit(4 if left > len(todo) else 0)


if __name__ == "__main__":
    main()
