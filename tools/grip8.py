"""Eight-string grips a hand can hold, and the nearest one when a grip breaks the rule.

His rule (16-17 December 2026): nothing stretches three frets (the fretted notes lie within two frets of each other), and
the fretted notes lie within six neighbouring strings: the two low strings can be barred with the strings above them, as
long as the high E and B aren't needed too - nobody barres all eight. Plus the site's own hand check (tools/hand.py).

    ok8(grip)                         True if the hand can hold it (grip: eight frets, low string first, -1 = not played)
    choose(grip, name, tuning, six)   the grip to use instead: top note kept, the bass kept (or the same note an octave
                                      off), every note of the chord but perhaps its plain 5th, the hand near where it was;
                                      the six-string page's own grip at the same spot wins when it qualifies
"""

import sys, os, itertools, json, re
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import hand as Hd
T8 = [33, 35, 40, 45, 50, 55, 59, 64]
T6 = [40, 45, 50, 55, 59, 64]
def span(f):
    fr = [x for x in f if x > 0]; return max(fr) - min(fr) if fr else 0
def width(f):
    ix = [i for i, x in enumerate(f) if x > 0]; return max(ix) - min(ix) if ix else 0
def ok8(f): return span(f) <= 2 and width(f) <= 5 and not Hd.trouble(list(f)) and Hd.fingers(list(f)) <= 4
def ok6(f): return not Hd.trouble(list(f)) and Hd.fingers(list(f)) <= 4
def snd(f, op): return [op[i] + x for i, x in enumerate(f) if x >= 0]
def pos(f):
    fr = [x for x in f if x > 0]; return min(fr) if fr else 0
def cands(pcs, op=T8, maxf=15):
    """every allowed grip whose notes all have these pitch classes, by window"""
    n = len(op); out = []
    for p in range(1, maxf - 1):
        opts = []
        for i in range(n):
            o = [-1] + [f for f in [0, p, p + 1, p + 2] if (op[i] + f) % 12 in pcs]
            opts.append(sorted(set(o)))
        for g in itertools.product(*opts):
            if sum(1 for x in g if x >= 0) < 2: continue
            fr = [x for x in g if x > 0]
            if fr and min(fr) != p: continue
            if not fr and p != 1: continue
            if ok8(g): out.append(list(g))
    return out
_C = {}
def fit(f, op=T8, prev=None):
    """the allowed grip nearest to f: same top note always; then the bass (exact, else same note an octave off),
    then as many of f's pitch classes, then f's exact pitches, then fewest frets moved."""
    f = list(f); ps = snd(f, op); pcs = frozenset(p % 12 for p in ps); bass, top = min(ps), max(ps)
    key = (pcs, tuple(op))
    if key not in _C: _C[key] = cands(set(pcs), op)
    best = None; home = pos(f)
    for g in _C[key]:
        q = snd(g, op)
        if max(q) != top: continue
        b = min(q)
        sb = 0 if b == bass else 1 if b % 12 == bass % 12 else 3
        miss = len(pcs - {x % 12 for x in q})
        lost = len(set(ps) - set(q)); extra = len(set(q) - set(ps))
        mv = abs(pos(g) - home) if pos(g) else 0
        same_str = sum(1 for i in range(len(f)) if (f[i] >= 0) != (g[i] >= 0))
        sc = (sb + 2 * miss, lost + extra, mv, same_str)
        if best is None or sc < best[0]: best = (sc, g)
    return best[1] if best else None, (best[0] if best else None)

"""Pick the grip an eight-string player would use instead of one the hand cannot hold."""
PC = {'C': 0, 'D': 2, 'E': 4, 'F': 5, 'G': 7, 'A': 9, 'B': 11}
def note_pc(s):
    m = re.match(r'([A-G])([#b♯♭]?)', s or '')
    if not m: return None
    return (PC[m.group(1)] + {'#': 1, '♯': 1, 'b': -1, '♭': -1, '': 0}[m.group(2)]) % 12
def root_of(name):
    name = (name or '').strip(); r = note_pc(name)
    b = None
    if '/' in name:
        tail = name.rsplit('/', 1)[1]
        if re.match(r'^[A-G][#b♯♭]?$', tail): b = note_pc(tail)
    return r, b
def choose(f, name, op=T8, ref6=None, prev=None):
    """f: the grip (low string first) that breaks the rule; ref6: the six-string page's grip at the same spot.
    Keeps the top note; the bass note (its pitch, or the same note an octave off); every note of the chord but
    perhaps its plain 5th; the hand near where it was. The six-string page's own grip wins when it qualifies."""
    f = list(f); ps = snd(f, op); pcs = frozenset(p % 12 for p in ps); bass, top = min(ps), max(ps)
    r, b = root_of(name)
    root = r if r is not None else bass % 12
    may_drop = {(root + 7) % 12} if (root + 7) % 12 != bass % 12 else set()
    need = set(pcs) - may_drop
    refpos = pos(f)
    six = None
    if ref6 and len(ref6) == 6:
        six = [-1, -1] + list(ref6)
        if pos(six): refpos = pos(six)
    key = (pcs, tuple(op))
    if key not in _C: _C[key] = cands(set(pcs), op)
    pool = list(_C[key])
    extra = []
    if six:
        extra.append(six)
        for i in (0, 1):                        # an open low string under the six-string grip where it is the bass note
            if op[i] % 12 == bass % 12 and op[i] < min(snd(six, op) or [99]):
                g = list(six); g[i] = 0; extra.append(g)
    best = None
    for g in pool + extra:
        if not ok8(g): continue
        q = snd(g, op)
        if not q: continue
        tp = 0 if max(q) == top else (10 + abs(max(q) - top) // 2)     # the top note kept, unless that leaves the chord too thin
        if tp and abs(max(q) - top) > 7: continue
        qb = min(q); qpc = {x % 12 for x in q}
        if not qpc <= set(pcs) | ({x % 12 for x in snd(six, op)} if six and g in extra else set()): continue
        sb = 0 if qb == bass else 1 if qb % 12 == bass % 12 else 50
        miss = len(need - qpc) * 20 + len((set(pcs) & may_drop) - qpc) * 2
        gp = pos(g) or refpos
        mv = max(0, abs(gp - refpos) - 1) * 4
        lost = len(set(ps) - set(q)) + len(set(q) - set(ps))
        bonus = -6 if (six and g == six) else -7 if g in extra else 0     # the six-string grip, better still with an open low string under it
        thin = max(0, min(4, len(ps)) - len(q)) * 5
        if prev and pos(prev) and pos(g): mv += max(0, abs(pos(g) - pos(prev)) - 2) * 2     # no big jump from the chord before
        sc = sb + miss + mv + lost + bonus + tp + thin
        if best is None or sc < best[0]: best = (sc, g)
    return (best[1], best[0]) if best else (None, None)
