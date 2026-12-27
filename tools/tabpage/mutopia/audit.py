#!/usr/bin/env python3
"""Read a built page the way a teacher would look over a fingering: where does the hand leap, where is a note
stopped that lies open under the hand, where do the bass strings go high.   python3 audit.py SLUG ..."""
import json, re, sys
OPEN = {40: 6, 45: 5, 50: 4, 55: 3, 59: 2, 64: 1}
for slug in sys.argv[1:]:
    s = open('/home/claude/mutopia/out/%s/page.html' % slug, encoding='utf-8').read()
    d = json.loads(re.search(r'<script id="tab-data" type="application/json">(.*?)</script>', s, re.S).group(1).replace('<\\/', '</'))
    N = d['notes']; bars = d['bars']
    def bar(q):
        lab = 0
        for b in bars[:-1]:
            if b[1] - 1e-6 <= q: lab = b[0]
        return lab
    qs = sorted({round(n['q'], 5) for n in N})
    byq = {q: [n for n in N if round(n['q'], 5) == q] for q in qs}
    leaps, stopped, high, shapes = [], [], [], d['shapes']
    prev = None
    for q in qs:
        fr = [n['f'] for n in byq[q] if n['f'] > 0]
        if fr:
            lo = min(fr)
            if prev and abs(lo - prev[1]) >= 5 and q - prev[0] <= 0.5: leaps.append((bar(q), prev[1], lo))
            prev = (q, lo)
        for n in byq[q]:
            if n['f'] > 0 and n['m'] in OPEN and OPEN[n['m']] != n['s'] and n['f'] <= 5 and n.get('h') is None: stopped.append((bar(q), n['s'], n['f']))
            if n['s'] >= 4 and n['f'] >= 8: high.append((bar(q), n['s'], n['f']))
    spans = [(sh['lo'], sh['hi']) for sh in shapes]
    print(slug, '| leaps', leaps[:12], '| stopped-but-open', len(stopped), stopped[:10], '| bass strings high', high[:10], '| shapes', len(shapes), 'max dots', max(len(sh['dots']) for sh in shapes))
