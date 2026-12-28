#!/usr/bin/env python3
"""Strings and frets for a piece read from a printed guitar edition.

The edition's own marks are law: a circled string number puts the note on that string, a 0 makes it an open
string, a finger 1-4 means it is stopped. Everything else is chosen the way the hand would: one position at a
time (the first finger at fret h, the others over the next three frets, four from the 5th fret up), every note
that is still sounding kept under its finger, a string never taken from a note that is still written to ring,
as little travel as the music allows, and the low positions and open strings these pieces were written for.
tools/hand.py has the last word on every grip.
"""
import itertools, os, sys
from fractions import Fraction as F

sys.path.insert(0, os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..')))
import hand

STD = [40, 45, 50, 55, 59, 64]
DROP_D = [38, 45, 50, 55, 59, 64]
MAXF = 19


def cands(n, tuning):
    out = []
    for s in range(6, 0, -1):
        f = n['m'] - tuning[6 - s]
        if not 0 <= f <= MAXF: continue
        if f > 12 and (s > 4 or (s == 4 and n.get('string') != 4)): continue                    # nothing above the 12th fret on the wound strings
        if (n.get('string_pick') or n.get('string')) and (n.get('string_pick') or n['string']) != s: continue
        if n.get('fing') == 0 and f != 0: continue
        out.append((s, f))
    if not out:                                           # a mark that can't be met (a misprint): the pitch decides
        out = [(s, n['m'] - tuning[6 - s]) for s in range(6, 0, -1) if 0 <= n['m'] - tuning[6 - s] <= MAXF]
        n['mark_ignored'] = True
    return out


def grip(pairs):
    g = [-1] * 6
    for s, f in pairs:
        g[6 - s] = f
    return g


def windows(frets):
    """Every hand position (first finger's fret) that holds these frets: [(h, stretch)]. Empty if no hand can."""
    fr = [f for f in frets if f > 0]
    if not fr: return None
    lo, hi = min(fr), max(fr)
    out = []
    for h in range(max(1, hi - 4), lo + 1):
        if hi - h <= 3: out.append((h, 0))
        elif h >= 5: out.append((h, 1))                  # the wide reach only from the 5th fret up
    return out


def solve(notes, tuning=STD, beam=160, start=1, slurs=False):
    """notes: dicts with q, d, m (+ fing, string). Sets n['s'], n['f'] on each; returns the list of troubles."""
    order = sorted(range(len(notes)), key=lambda i: (notes[i]['q'], notes[i]['m']))
    groups = []
    for i in order:
        if groups and notes[groups[-1][0]]['q'] == notes[i]['q']: groups[-1].append(i)
        else: groups.append([i])
    states = [(0.0, start, {}, (), None)]                 # cost, hand, placements, ringing, when a finger last came down
    for g in groups:
        t = notes[g[0]]['q']
        opts = [cands(notes[i], tuning) for i in g]
        combos = []
        for crossed in (False, True):                      # a lower note on a higher string only where nothing else can hold it
            for combo in itertools.product(*opts):
                ss = [c[0] for c in combo]
                if len(set(ss)) < len(ss): continue
                if not crossed and any(combo[a][0] <= combo[a + 1][0] for a in range(len(g) - 1)): continue
                if hand.trouble(grip(combo)): continue
                combos.append(combo)
            if combos: break
        if not combos:
            raise ValueError('no grip for the notes at beat %s: %s' % (float(t), [notes[i]['m'] for i in g]))
        new = []
        for cost, h, pl, ring, tf in states:
            gap = float(t - tf) if tf is not None else 4.0      # while open strings sound, the hand is free to move
            still = [j for j in ring if notes[j]['q'] + notes[j]['d'] > t]
            for combo in combos:
                c = cost
                ss = {s for s, f in combo}
                cut = [j for j in still if pl[j][0] in ss and notes[j]['m'] not in [notes[i]['m'] for i in g]]
                c += 9.0 * len(cut)
                keep = [j for j in still if pl[j][0] not in ss]
                held = [pl[j] for j in keep]
                both = list(combo) + held
                ws = windows([f for s, f in both])
                if ws is not None and (not ws or hand.trouble(grip(both))):
                    # the held notes can't stay under the hand: they are let go (counted, and listed afterwards)
                    ws = windows([f for s, f in combo])
                    c += 7.0 * len([1 for s, f in held if f > 0])
                    if ws is not None and not ws: continue
                base = c
                for (s, f), i in zip(combo, g):
                    n = notes[i]
                    base += 0.12 * f + (0.25 * (f - 7) if f > 7 else 0)
                    if n.get('fing') and f == 0: base += 12.0          # a printed finger on what we play open
                    if n.get('minf') and 0 < f < n['minf']: base += 3.0   # the position the edition sets for its own tablature
                    sf = n.get('slur_from')
                    if sf is not None:
                        k = next((j for j in reversed(list(pl.keys())[-16:]) if notes[j] is sf), None)
                        if k is not None and pl[k][0] != s: base += 4.0     # a slur is played on one string
                    # the same pitch a moment ago: the same place
                    for j in reversed(list(pl.keys())[-10:]):
                        if notes[j]['m'] == n['m']:
                            if pl[j] != (s, f): base += 0.9
                            break
                pl2 = dict(pl)
                for i, cmb in zip(g, combo): pl2[i] = cmb
                ring2 = tuple(keep) + tuple(g)
                if ws is None:                                        # open strings only: the hand stays where it is
                    new.append((base, h, pl2, ring2, tf)); continue
                for h2, stretch in ws:
                    c = base + abs(h2 - h) * (1.0 + 1.2 / max(gap, 0.25)) + 1.5 * stretch
                    for (s, f), i in zip(combo, g):
                        k = notes[i].get('fing')
                        if k and f > 0: c += 2.5 * abs((f - k + 1) - h2)
                    new.append((c, h2, pl2, ring2, t if any(f > 0 for s, f in combo) else tf))
        if not new:
            raise ValueError('no fingering at beat %s' % float(t))
        new.sort(key=lambda x: x[0])
        seen, states = set(), []
        for st in new:
            key = (st[1], tuple(sorted(st[2][j] for j in st[3])))
            if key in seen: continue
            seen.add(key); states.append(st)
            if len(states) >= beam: break
    best = states[0][2]
    for i, (s, f) in best.items():
        notes[i]['s'], notes[i]['f'] = s, f
    return states[0][0]


def lift(notes, tuning=STD):
    """Where the edition writes a note to last while the hand has to be somewhere else, the player lets it go. The
    held notes that make a grip no hand can hold are ended there (written length kept in wd); the notes struck are
    never touched. Returns [(note, where it is let go)]."""
    out = []
    for q in sorted({n['q'] for n in notes}):
        while True:
            live = [n for n in notes if n['q'] <= q < n['q'] + n['d']]
            last = {}
            for n in sorted(live, key=lambda n: n['q']): last[n['s']] = n          # a string holds its latest note
            live = list(last.values())
            if not hand.trouble(grip([(n['s'], n['f']) for n in live])): break
            held = sorted([n for n in live if n['q'] < q and n['f'] > 0], key=lambda n: n['q'])
            if not held: break
            one = [h for h in held if not hand.trouble(grip([(n['s'], n['f']) for n in live if n is not h]))]
            h = (one or held)[0]
            h['d'] = q - h['q']; out.append((h, q))
    return out


def review(notes, tuning=STD):
    """Everything a player would trip on, found again from the finished strings and frets (not from the solver)."""
    out = {'pitch': [], 'cut': [], 'grip': [], 'reach': [], 'marks': []}
    for n in notes:
        if tuning[6 - n['s']] + n['f'] != n['m']: out['pitch'].append(n)
        if n.get('string') and n['string'] != n['s']: out['marks'].append(('string', n))
        if n.get('fing') == 0 and n['f'] != 0: out['marks'].append(('open', n))
        if n.get('fing') and n['f'] == 0: out['marks'].append(('stopped', n))
    ns = sorted(notes, key=lambda n: n['q'])
    last = {}
    for n in ns:
        p = last.get(n['s'])
        if p is not None and p['q'] + p['d'] > n['q'] and p['q'] < n['q'] and p['m'] != n['m']:
            out['cut'].append((p, n))
        last[n['s']] = n
    # every moment's grip: the notes struck and the ones still under a finger (till their end or their string is retaken)
    stop = {}
    last = {}
    for n in reversed(ns):
        stop[id(n)] = min(n['q'] + n['d'], last[n['s']]['q']) if n['s'] in last and last[n['s']]['q'] > n['q'] else n['q'] + n['d']
        last[n['s']] = n
    qs = sorted({n['q'] for n in ns})
    live = []
    k = 0
    for q in qs:
        live = [n for n in live if stop[id(n)] > q]
        while k < len(ns) and ns[k]['q'] == q:
            live.append(ns[k]); k += 1
        g = grip([(n['s'], n['f']) for n in live])
        tr = hand.trouble(g)
        if tr: out['grip'].append((q, hand.fstr(g), tr))
    return out
