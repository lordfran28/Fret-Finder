#!/usr/bin/env python3
"""What a probed score holds, in short, to write its page from.  python3 facts.py REL.ly"""
import sys, re, os, collections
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
print(f, len(ns), 'notes', len(bs), 'bars', 'ts', p['steps'][0]['ts'], 'voices', collections.Counter(n['vname'] or n['voice'] for n in ns))
print('durations', collections.Counter(float(n['d']) for n in ns).most_common(6))
pos = []
for k, b in enumerate(bs, 1):
    g = [n for n in ns if b[0] <= n['q'] < b[0] + b[1]]
    fr = [n['f'] for n in g if n['f'] > 0]
    pos.append('%d:%s' % (k, ('%d-%d' % (min(fr), max(fr))) if fr else 'open'))
print('frets by bar:', ' '.join(pos))
print('open strings used:', collections.Counter(n['s'] for n in ns if n['f'] == 0))
print('lowest', min(n['m'] for n in ns), 'highest', max(n['m'] for n in ns), 'marks f/s', sum(1 for n in ns if n['fing']), sum(1 for n in ns if n['string']))
print({k: len(v) for k, v in rv.items()})
