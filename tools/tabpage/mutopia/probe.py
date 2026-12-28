#!/usr/bin/env python3
"""Try every guitar score under the Mutopia folders: does LilyPond read it, do our notes equal its MIDI, does a hand hold it."""
import glob, json, os, re, subprocess, sys, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import lydump, lyread, fingering
ROOT = '/home/claude/mutopia/mp/ftp'; WORK = '/home/claude/mutopia/probe'; OUT = os.environ.get('PROBE_OUT', '/home/claude/mutopia/probe.jsonl')
done = {json.loads(l)['ly'] for l in open(OUT)} if os.path.exists(OUT) else set()
files = [l.split(' | ')[0][4:] for l in open(os.environ.get('PROBE_LIST', '/home/claude/mutopia/list.txt'))]
pat = sys.argv[1] if len(sys.argv) > 1 else '.'
for f in files:
    if f in done or not re.search(pat, f): continue
    r = {'ly': f}
    try:
        raw = open(os.path.join(ROOT, f), errors='replace').read()
        r['lowD'] = bool(re.search(r'6.{0,12}(=|en|in|to|a)\s*(D|Re|ré)\b|drop', raw, re.I))
        w = os.path.join(WORK, re.sub(r'\W+', '_', f))
        if os.environ.get('REUSE') and os.path.exists(os.path.join(w, 'dump.tsv')): rc, log = 0, ''
        else: rc, n, log = lydump.run(os.path.join(ROOT, f), w)
        r['rc'] = rc
        if rc: r['log'] = log[-300:]
        p = lyread.load(w); r['scores'] = p['nscores']
        ns = lyread.notes(p); r['notes'] = len(ns); r['lo'] = min(n['m'] for n in ns); r['hi'] = max(n['m'] for n in ns)
        r['arts'] = sorted({a for _, a in p['arts']}); r['harm'] = sum(1 for n in ns if n['harm']); r['grace'] = sum(1 for n in ns if n['grace'])
        r['marks'] = [sum(1 for n in ns if n['fing'] is not None), sum(1 for n in ns if n['string'])]
        end = max(n['q'] + n['d'] for n in ns); bs = [b for b in lyread.bars(p, end) if b[0] < end]; r['bars'] = len(bs)
        r['barlens'] = sorted({float(b[1]) for b in bs})
        mids = sorted(glob.glob(os.path.join(w, '*.mid*'))); r['midis'] = len(mids)
        if mids:
            sh = lyread.midi_octave(ns, mids[0]); r['shift'] = sh
            r['lostgrace'] = len(lyread.graces_from_midi(ns, mids[0], sh))
            d, l, tempo = lyread.midi_check(ns, mids[0], sh); r['diff'] = len(d); r['lens'] = len(l); r['bpm'] = round(60e6 / tempo, 1) if tempo else None
        lyread.settle_graces(ns)
        tun = fingering.DROP_D if r['lo'] < 40 else fingering.STD
        t = time.time(); fingering.solve(ns, tun); rv = fingering.review(ns, tun); r['review'] = {k: len(v) for k, v in rv.items()}; r['solve'] = round(time.time() - t, 1)
        r['maxfret'] = max(n['f'] for n in ns)
    except Exception as e:
        r['error'] = repr(e)[:300]
    open(OUT, 'a').write(json.dumps(r) + '\n'); print(json.dumps(r)[:400], flush=True)
