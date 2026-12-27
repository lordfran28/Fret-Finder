#!/usr/bin/env python3
"""Print a built page's tab bar by bar, to read the fingering over.   python3 show.py OUT/SLUG/page.html [from to]"""
import json, re, sys
s = open(sys.argv[1], encoding='utf-8').read()
d = json.loads(re.search(r'<script id="tab-data" type="application/json">(.*?)</script>', s, re.S).group(1).replace('<\\/', '</'))
a = int(sys.argv[2]) if len(sys.argv) > 2 else 0; b = int(sys.argv[3]) if len(sys.argv) > 3 else 10 ** 6
for k, bar in enumerate(d['bars'][:-1]):
    if not (a <= (bar[0] or 0) <= b): continue
    ns = [n for n in d['notes'] if bar[1] - 1e-6 <= n['q'] < bar[1] + bar[2] - 1e-6]
    qs = sorted({round(n['q'], 4) for n in ns})
    rows = []
    for s_ in range(1, 7):
        row = ''
        for q in qs:
            x = [n for n in ns if round(n['q'], 4) == q and n['s'] == s_]
            row += ('%2d' % x[0]['f'] if x else ' -') + ' '
        rows.append(row)
    print('bar', bar[0], ' beats', ' '.join('%g' % (q - bar[1]) for q in qs))
    print('\n'.join(rows))
