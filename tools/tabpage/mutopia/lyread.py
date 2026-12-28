#!/usr/bin/env python3
"""ffdump.ly's lines -> the piece as plain notes, and LilyPond's own MIDI of it to check them against.

    piece = lyread.load(workdir)          # after lydump.run()
    piece['notes']  [{q, d, m, voice, fing, string, harm, grace, slur_from, ...}]  q and d in quarter notes
    piece['bars']   [(q of its start, length, pickup?)]
    piece['arts']   every articulation, trill or glissando the score marks (so none is passed over unseen)
    lyread.midi_check(piece, midi_path) -> list of differences (empty when the notes are LilyPond's notes)
"""
import glob, os
from fractions import Fraction as F


def mom(a, b):
    def fr(x):
        n, d = x.split('/'); return F(int(n), int(d))
    return fr(a), fr(b)


def load(work, score=0):
    lines = [l.rstrip('\n').split('\t') for l in open(os.path.join(work, 'dump.tsv'), encoding='utf-8')]
    # split into scores: the clock going back to the start begins the next one
    scores, cur, last = [], [], None
    for l in lines:
        if l[0] == 'B':
            t = mom(l[1], l[2])[0]                 # the main clock only: a grace note's own time can run behind
            if last is not None and t < last:
                scores.append(cur); cur = []
            last = t
        cur.append(l)
    scores.append(cur)
    # an event line comes before the B line of its moment; move leading event lines of a new score back to it
    fixed = []
    for i, sc in enumerate(scores):
        fixed.append(sc)
    for i in range(len(fixed) - 1):
        tail = []
        while fixed[i] and fixed[i][-1][0] != 'B':
            tail.insert(0, fixed[i].pop())
        fixed[i + 1] = tail + fixed[i + 1]
    lines = fixed[score]
    notes, arts, steps = [], [], []
    ties, fings, strs, slurs, gliss = [], [], [], [], []
    for l in lines:
        k = l[0]
        if k == 'B':
            main, grace = mom(l[1], l[2])
            mp = mom(l[4], l[5])[0]; ml = mom(l[6], l[7])[0]
            steps.append(dict(t=main, g=grace, bar=int(l[3]), mp=mp, ml=ml, ts=l[8]))
            continue
        if 'Tab' in l[2]:
            continue
        main, grace = mom(l[3], l[4])
        key = (l[1], main, grace)
        if k == 'N':
            ln = mom(l[6], l[7])[0]
            a = [x for x in (l[9].split(',') if len(l) > 9 and l[9] else [])]
            n = dict(voice=l[1], vname=(l[10] if len(l) > 10 else ''), staff=l[2], t=main, g=grace, semi=int(l[5]), len=ln,
                     clef=int(l[8]), minf=(int(l[11]) if len(l) > 11 and l[11].isdigit() else 0), fing=None, string=None, tie=False, harm=False, key=key)
            for x in a:
                if x.startswith('f') and x[1:].isdigit(): n['fing'] = int(x[1:])
                elif x.startswith('s') and x[1:].isdigit(): n['string'] = int(x[1:])
                elif x == 'tie': n['tie'] = True
                elif x == 'harm': n['harm'] = True
                elif x.startswith('a:'): arts.append((main, x[2:]))
                elif x.startswith('slur'): slurs.append((key, int(x[4:])))
                elif x.startswith('x:'): arts.append((main, x))
            notes.append(n)
        elif k == 'T': ties.append(key)
        elif k == 'F': fings.append((key, int(l[5]) if l[5].lstrip('-').isdigit() else None))
        elif k == 'G': strs.append((key, int(l[5])))
        elif k == 'S': slurs.append((key, int(l[5])))
        elif k == 'A':
            arts.append((main, l[5]))
            if l[5] == 'glissando': gliss.append(key)
    by = {}
    for n in notes:
        by.setdefault(n['key'], []).append(n)
    for key in ties:
        for n in by.get(key, []): n['tie'] = True
    loose = []
    for key, v in fings:
        g = by.get(key, [])
        if len(g) == 1 and v is not None: g[0]['fing'] = v
        else: loose.append(('finger', key[1], v, len(g)))
    for key, v in strs:
        g = by.get(key, [])
        if len(g) == 1: g[0]['string'] = v
        else: loose.append(('string', key[1], v, len(g)))
    return dict(raw=notes, steps=steps, arts=arts, slurs=slurs, gliss=gliss, loose=loose, nscores=len(scores))


def notes(piece, shift=None):
    """Sounding notes: ties joined, voices that share a note head counted once. q, d in quarter notes."""
    raw = sorted(piece['raw'], key=lambda n: (n['t'] + n['g'], n['semi']))
    out = []
    for n in raw:
        sh = shift if shift is not None else (0 if n['clef'] == -7 else -12 if n['clef'] == 0 else None)
        assert sh is not None, ('clef', n['clef'])
        out.append(dict(q=(n['t'] + n['g']) * 4, d=n['len'] * 4, m=60 + n['semi'] + sh, voice=n['voice'], vname=n['vname'],
                        minf=n['minf'], fing=n['fing'], string=n['string'], tie=n['tie'], harm=n['harm'], grace=n['g'] != 0,
                        key=n['key']))
    # ties: a tied note takes in the note of its pitch that starts where it ends (same voice first)
    out.sort(key=lambda n: (n['q'], n['m']))
    dead = set()
    for i, n in enumerate(out):
        if i in dead: continue
        while n['tie']:
            end = n['q'] + n['d']
            c = [j for j in range(len(out)) if j not in dead and j != i and out[j]['m'] == n['m'] and out[j]['q'] == end]
            c.sort(key=lambda j: out[j]['voice'] != n['voice'])
            if not c:
                n['tie'] = False; n['tie_open'] = True; break
            j = c[0]; dead.add(j)
            n['d'] += out[j]['d']; n['tie'] = out[j]['tie']
            n.setdefault('tied_keys', []).append(out[j]['key'])
    out = [n for i, n in enumerate(out) if i not in dead]
    # one note per pitch per onset: the longest stays and keeps the other's marks
    best = {}
    for n in out:
        k = (n['q'], n['m'], n['grace'])               # a grace note is never the same note as one on the beat
        if k not in best: best[k] = n; continue
        b = best[k]
        if n['d'] > b['d']:
            n, b = b, n; best[k] = b
        b.setdefault('also', []).append(n['voice'])
        b.setdefault('also_keys', []).append(n['key'])
        for f in ('fing', 'string'):
            if b[f] is None: b[f] = n[f]
        b['harm'] = b['harm'] or n['harm']
    return sorted(best.values(), key=lambda n: (n['q'], n['m']))


def bars(piece, end):
    """[(q of start, length in quarters, bar number as printed)] from the engraver's own bar clock."""
    seen, out = set(), []
    for s in piece['steps']:
        q = s['t'] * 4
        start = q - s['mp'] * 4 if s['mp'] >= 0 else None
        if start is None:
            # a pickup: it ends where the bar clock reaches zero
            stop = q - s['mp'] * 4
            if not out or out[-1][3] != stop or not out[-1][4]:
                if not out or out[-1][0] + out[-1][1] <= q:
                    out.append([q, stop - q, s['bar'], stop, True])
            continue
        if start in seen: continue
        seen.add(start)
        out.append([start, s['ml'] * 4, s['bar'], start + s['ml'] * 4, False])
    out.sort(key=lambda b: b[0])
    res = []
    for i, b in enumerate(out):
        nxt = out[i + 1][0] if i + 1 < len(out) else None
        ln = (nxt - b[0]) if nxt is not None else max(F(0), min(b[1], end - b[0]) if end > b[0] else b[1])
        if nxt is None and end - b[0] > b[1]: ln = end - b[0]
        if ln > 0: res.append((b[0], ln, b[2], b[4]))
    return res


LATE = {}      # path -> [(beat, ticks)]: from that beat on LilyPond's MIDI runs that many ticks late (it says so in its log)


SNAP = {}      # path -> our own onsets and ends: a quintuplet doesn't fit MIDI's whole ticks, so a time within two ticks of ours is ours


def snap_to(ns, path):
    SNAP[path] = sorted({n['q'] for n in ns} | {n['q'] + n['d'] for n in ns})


def midi_notes(path):
    """LilyPond's MIDI as [(q, length, midi)] in quarter notes, exact fractions."""
    import mido
    mf = mido.MidiFile(path)
    tpq = mf.ticks_per_beat
    out, tempo = [], None
    for tr in mf.tracks:
        t, on = 0, {}
        for msg in tr:
            t += msg.time
            if msg.type == 'set_tempo' and tempo is None: tempo = msg.tempo
            if msg.type == 'note_on' and msg.velocity > 0:
                on.setdefault((msg.channel, msg.note), []).append(t)
            elif msg.type in ('note_off', 'note_on'):
                st = on.get((msg.channel, msg.note))
                if st:
                    s = st.pop(0); out.append((F(s, tpq), F(t - s, tpq), msg.note))
    late = [(F(q), F(t, tpq)) for q, t in LATE.get(path, [])]
    if late:
        by = lambda x: x - sum((t for q, t in late if x > q), F(0))
        out = [(by(q), by(q + d) - by(q), m) for q, d, m in out]
    if path in SNAP:
        import bisect
        pts = SNAP[path]
        def near(x):
            i = bisect.bisect_left(pts, x)
            c = [p for p in pts[max(0, i - 1):i + 1] if abs(p - x) <= F(2, tpq)]
            return min(c, key=lambda p: abs(p - x)) if c else x
        out = [(near(q), near(q + d) - near(q), m) for q, d, m in out]
    return sorted(out), tempo


def graces_from_midi(ns, path, shift=0):
    """A grace note has no length of its own in the bar. LilyPond plays it just before the note it leans on;
    its place and length are taken from LilyPond's MIDI, so the page plays it exactly as LilyPond does.
    Returns the grace notes that found no partner."""
    mid, _ = midi_notes(path)
    lost, used = [], set()
    taken = {(n['q'], n['m']) for n in ns if not n['grace']}
    for n in sorted([n for n in ns if n['grace']], key=lambda n: n['q']):
        main = n['key'][1] * 4
        c = [(i, q, d) for i, (q, d, m) in enumerate(mid) if m + shift == n['m'] and main - 2 <= q < main and i not in used and (q, m + shift) not in taken]
        if not c: lost.append(n); continue
        # graces before one beat keep their order: the earliest unused MIDI note for the earliest grace
        c.sort(key=lambda x: x[1])
        want = n['q']
        i, q, d = min(c, key=lambda x: abs(x[1] - want)) if len(c) > 1 else c[0]
        used.add(i); n['q'], n['d'] = q, d
    return lost


def midi_check(ns, path, shift=0):
    """Differences between our notes and LilyPond's MIDI: by onset and pitch, then by length.
    MIDI can't hold one pitch twice at once on a channel: where a pitch is struck again while it is still written
    to sound (two voices on one note), the MIDI's first note ends there, and that is not counted as a difference."""
    mid, tempo = midi_notes(path)
    q0 = min((n['q'] for n in ns), default=F(0))
    off = -q0 if q0 < 0 else F(0)                # MIDI can't start before zero
    ours = {}
    for n in ns:
        ours[(n['q'] + off, n['m'])] = n['d']
    theirs = {}
    for q, d, m in mid:
        k = (q, m + shift)
        theirs[k] = max(theirs.get(k, F(0)), d)
    diff = []
    for k in sorted(set(ours) | set(theirs)):
        if k not in theirs: diff.append(('only on the page', float(k[0]), k[1]))
        elif k not in ours: diff.append(('only in the MIDI', float(k[0]), k[1]))
    bypitch = {}
    for (q, m) in ours: bypitch.setdefault(m, []).append(q)
    for m in bypitch: bypitch[m].sort()
    lens = []
    graces = {n['q'] + off for n in ns if n['grace']}
    for k in sorted(set(ours) & set(theirs)):
        if ours[k] == theirs[k]: continue
        later = [q for q in bypitch[k[1]] if k[0] < q < k[0] + ours[k]]
        if later and theirs[k] == later[0] - k[0]: continue
        if later and theirs[k] >= ours[k]: continue        # the later strike's note-off closed the wrong one
        if theirs[k] < ours[k] and any(abs(k[0] + theirs[k] - g) < F(1, 100) for g in graces): continue   # LilyPond's MIDI stops a voice for the grace note that follows it
        lens.append((float(k[0]), k[1], float(ours[k]), float(theirs[k])))
    return diff, lens, tempo


def midi_octave(ns, path):
    """Some scores shift their MIDI by an octave (\\transpose in the \\midi score) and some don't: the octave the
    MIDI is in says nothing about the guitar, so it is lined up with the notes before the two are compared."""
    mid, _ = midi_notes(path)
    main = [(n['q'], n['m']) for n in ns if not n['grace']]
    q0 = min((q for q, m in main), default=F(0)); off = -q0 if q0 < 0 else F(0)
    have = {(q, m) for q, d, m in mid}
    return max((0, -12, 12), key=lambda sh: sum(1 for q, m in main if (q + off, m - sh) in have))


def close_gaps(ns, bs):
    """A repeated half that begins with an upbeat should end short by that upbeat. Where the engraving fills the last
    bar with a rest and then plays the upbeat as well, the music would stop for that long at every repeat. Those
    rests are taken out (only silence: a note sounding there is an error). Notes and bars move up; mq keeps the
    score's own clock. Returns the bars, and the places closed."""
    full = max(set(b[1] for b in bs), key=lambda x: sum(1 for b in bs if b[1] == x))
    gaps = [(b[0] - b[1], b[1]) for a, b in zip(bs, bs[1:]) if a[1] == full and b[1] < full and b[1] <= full / 2
            and not any(n['q'] < b[0] and n['q'] + n['d'] > b[0] - b[1] for n in ns)]
    def by(x): return x - sum((l for g, l in gaps if x > g), F(0))
    for n in ns: n['q'] = by(n['q'])
    out = []
    for b in bs:
        a, z = by(b[0]), by(b[0] + b[1])
        out.append((a, z - a, b[2], b[3] or any(b[0] == g + l for g, l in gaps)))
    return out, [float(g) for g, l in gaps]


def settle_graces(ns):
    """Grace notes on the page. LilyPond's MIDI starts them where their written value falls before the beat, which can
    be on top of another voice's note; a player squeezes them in right before the note they lean on. Each run of
    graces goes there, after whatever sounds before it, and the note before it in its own voice gives up that time.
    Every note keeps the MIDI's own place and its written length (mq, wd) for the proof."""
    for n in ns: n['mq'], n['wd'] = n['q'], n['d']
    main = sorted({n['q'] for n in ns if not n['grace']})
    runs = {}
    for n in ns:
        if n['grace']: runs.setdefault(n['key'][1] * 4, []).append(n)
    for q, g in runs.items():
        starts = sorted({n['q'] for n in g})
        before = [x for x in main if x < q]
        room = q - before[-1] if before else F(1)
        step = min(F(1, 8), room / 2 / len(starts))
        for n in g:
            n['q'] = q - step * (len(starts) - starts.index(n['q'])); n['d'] = step
        for n in ns:
            if not n['grace'] and n['voice'] in {x['voice'] for x in g} and n['q'] < q and n['q'] + n['d'] == q:
                n['d'] -= step * len(starts)
    ns.sort(key=lambda n: (n['q'], n['m']))
    return len(runs)
