#!/usr/bin/env python3
"""The fixtures in tests/fixtures/, and the faults on the shelf's pages that need no browser.

  python3 -m http.server 8231 --bind 127.0.0.1     (from the top folder)
  python3 tests/run.py [PORT]
"""
import glob, os, re, sys

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
fails = []


def check(ok, what):
    print(("ok   " if ok else "FAIL ") + what)
    if not ok:
        fails.append(what)


def shelf():
    """every page has a viewport tag; every file a page names is in its folder"""
    no_vp, missing = [], []
    for f in sorted(glob.glob(os.path.join(ROOT, "songs/*/*.html")) + glob.glob(os.path.join(ROOT, "studies/*/*.html"))):
        s = open(f, encoding="utf-8", errors="replace").read()
        rel = os.path.relpath(f, ROOT)
        if not re.search(r'<meta[^>]+name=["\']?viewport', s, re.I):
            no_vp.append(rel)
        refs = set(re.findall(r'(?:src|href)=["\']([^"\'#?<>{}$+ ]+)', s))
        refs |= set(re.findall(r'["\']([\w\-.%]+\.(?:mp3|mp3\.locked|m4a|m4a\.locked|ogg|wav|webp|jpg|png))["\']', s))
        for r in sorted(refs):
            if re.match(r"^(https?:|data:|mailto:|javascript:|//)", r) or "." not in r.split("/")[-1] and not r.endswith("/"):
                continue
            if not os.path.exists(os.path.normpath(os.path.join(os.path.dirname(f), r))):
                missing.append(rel + " names " + r)
    check(not no_vp, "every page has a viewport tag" + (": " + ", ".join(no_vp) if no_vp else ""))
    check(not missing, "every file a page names is there" + (": " + "; ".join(missing) if missing else ""))


def browser(port):
    from playwright.sync_api import sync_playwright
    base = "http://127.0.0.1:%s/tests/fixtures/" % port
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_context(viewport={"width": 390, "height": 844}).new_page()
        errs = []
        page.on("pageerror", lambda e: errs.append(str(e)))

        # the low option on a long song
        page.goto(base + "low-option.html", wait_until="load")
        page.wait_for_selector(".ffg")
        page.wait_for_timeout(600)
        r = page.evaluate("""() => {
            const st = [...document.querySelectorAll('.step')], nx = st[0].querySelectorAll('.ffg button')[1];
            const t = performance.now(); nx.click(); const ms = performance.now() - t;
            const low = st.filter(s => s.classList.contains('ff-low') && (s.querySelector(':scope > svg.dg').getAttribute('aria-label') || '').endsWith('x02210')).length;
            const n = +st[0].querySelector('.ffg-n').textContent.split('/')[1], seen = {}; let twice = '';
            for (let k = 1; k < n; k++) { const a = st[0].querySelector(':scope > svg.dg').getAttribute('aria-label'); if (seen[a]) twice = a; seen[a] = 1; nx.click(); }
            // back on the page's own grip: the whole group follows
            const own = st.filter(s => !s.classList.contains('ff-alt') && s.querySelector(':scope > svg.dg').getAttribute('aria-label') === 'Am, 5xx555').length;
            const kept = Object.keys(JSON.parse(localStorage.getItem('ff.grip:' + location.pathname) || '{}')).length;
            // low again, then a diagram further down is stepped on from its low grip: it shows its third way, and
            // since one diagram left the low progression the others go back to their own grips
            st[0].querySelectorAll('.ffg button')[1].click();
            const far = st[200]; far.querySelectorAll('.ffg button')[1].click();
            const res = { ms, low, n, twice, own, kept, farNum: far.querySelector('.ffg-n').textContent, farLow: far.classList.contains('ff-low'), lowLeft: document.querySelectorAll('.step.ff-low').length, saved: Object.keys(JSON.parse(localStorage.getItem('ff.grip:' + location.pathname) || '{}')).length };
            far.querySelectorAll('.ffg button')[0].click();   // and back to low: all of them again
            return res;
        }""")
        check(r["ms"] < 1500, "low option: the first tap answers at once (%d ms for 240 diagrams)" % r["ms"])
        check(r["low"] == 240, "low option: every diagram of the progression switches (%d of 240)" % r["low"])
        check(not r["twice"], "arrows: no grip drawn twice in one list" + (" (%s)" % r["twice"] if r["twice"] else ""))
        check(r["own"] == 240 and r["kept"] == 0, "low option: going round to the page's own grip brings them all back (%d, %d kept)" % (r["own"], r["kept"]))
        check(r["farNum"].startswith("3/") and not r["farLow"] and r["lowLeft"] == 0 and r["saved"] == 1, "low option: a diagram switched by another steps on from the low grip (%s, %d still low, %d kept)" % (r["farNum"], r["lowLeft"], r["saved"]))
        # the choice is kept: the page opens low again, without working every list out
        page.reload(wait_until="load")
        page.wait_for_selector(".ffg")
        page.wait_for_timeout(600)
        r = page.evaluate("() => ({ low: document.querySelectorAll('.step.ff-low').length, num: document.querySelector('.step .ffg-n').textContent })")
        check(r["low"] == 240 and r["num"].startswith("2/"), "low option: kept when the page opens again (%d low, counter %s)" % (r["low"], r["num"]))

        # a locked copy without a viewport tag (the key and file are stood in for; only the writing-in is tested)
        page.goto(base + "no-viewport.html", wait_until="load")
        page.wait_for_function("() => document.body && document.body.textContent.includes('the copy')", timeout=5000)
        check(page.evaluate("() => !!document.querySelector('meta[name=viewport]')"), "locked copy: a page without a viewport tag gets one")

        check(not errs, "no script errors" + (": " + " | ".join(errs[:3]) if errs else ""))
        b.close()


if __name__ == "__main__":
    shelf()
    browser(sys.argv[1] if len(sys.argv) > 1 else "8231")
    print("\n%d failed" % len(fails) if fails else "\nall passed")
    sys.exit(1 if fails else 0)
