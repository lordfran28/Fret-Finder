#!/usr/bin/env python3
"""Solve a probed score and print its tab.  python3 peek.py REL.ly [from to]  (bars as played)"""
import sys, re, os
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import lyread as R, fingering as FG
f = sys.argv[1]; w = '/home/claude/mutopia/probe/' + re.sub(r'\W+', '_', f)
p = R.load(w)
ns = R.notes(p)
m_ = sorted(__import__('glob').glob(w + '/*.mid*'))
if m_: R.graces_from_midi(ns, m_[0], R.midi_octave(ns, m_[0]))
R.settle_graces(ns)
tun = FG.DROP_D if min(n['m'] for n in ns) < 40 else FG.STD
for n in ns:
    if n.get('string') and n.get('fing') == 0 and tun[6 - n['string']] != n['m']: n['fing'] = None
FG.solve(ns, tun); rv = FG.review(ns, tun)
end = max(n['q'] + n['d'] for n in ns); bs = [b for b in R.bars(p, end) if b[0] < end]
a = int(sys.argv[2]) if len(sys.argv) > 2 else 1; z = int(sys.argv[3]) if len(sys.argv) > 3 else 8
cutq = {c[0]['q'] for c in rv['cut']}
for k, b in enumerate(bs, 1):
    if not a <= k <= z: continue
    g = [n for n in ns if b[0] <= n['q'] < b[0] + b[1]]
    qs = sorted({n['q'] for n in g})
    print('bar %d (%s beats)%s' % (k, float(b[1]), '  CUT' if any(n['q'] in cutq for n in g) else ''))
    for s in range(1, 7):
        row = ''
        for q in qs:
            x = [n for n in g if n['q'] == q and n['s'] == s]
            row += (('%2d' % x[0]['f']) + (str(x[0]['fing']) if x[0]['fing'] is not None else ' ') if x else ' - ') + ' '
        print(row)
for k, n in rv['marks']: print('  mark', k, 'bar', next(i for i, b in enumerate(bs, 1) if b[0] <= n['q'] < b[0] + b[1]), 'beat', float(n['q']), 'midi', n['m'], 'on', n['s'], n['f'], 'finger', n['fing'], 'string', n['string'])
print({k: len(v) for k, v in rv.items()}, 'cut bars', sorted({next(i for i, b in enumerate(bs, 1) if b[0] <= c[0]['q'] < b[0] + b[1]) for c in rv['cut']}))
