"""Every chord an 8-string guitar can actually hold with its bass on one of the two
low strings. Not the 6-string grip widened: a chord built for eight strings.

   OPEN index 0 = string 8 (low A) ... index 7 = string 1 (high E)
"""
import itertools, sys
sys.path.insert(0, '/home/claude/low8')
try:
    import chordspec as CH
except ImportError:
    import chords as CH
import hand as Hd

TUNE8 = [33, 35, 40, 45, 50, 55, 59, 64]      # A1 B1 E2 A2 D3 G3 B3 E4
MAXF = 14


reach = Hd.reach
fingers = Hd.fingers


def held(f):
    return [x for x in f if x > 0]


def playable(f):
    return not Hd.trouble(f)


def sounding(f):
    return [i for i, x in enumerate(f) if x >= 0]


def pcs(f, open_=TUNE8):
    return {(open_[i] + x) % 12 for i, x in enumerate(f) if x >= 0}


def notes(f, open_=TUNE8):
    return [open_[i] + x for i, x in enumerate(f) if x >= 0]


def gaps(f):
    """Unused strings between the lowest and highest sounding string, and how
    many of them sit right above the bass (the thumb can jump those cheaply)."""
    s = sounding(f)
    if len(s) < 2:
        return 0, 0
    inner = [i for i in range(s[0] + 1, s[-1]) if f[i] < 0]
    atbass = 0
    for i in range(s[0] + 1, s[-1]):
        if f[i] < 0:
            atbass += 1
        else:
            break
    return len(inner), atbass


def find(name, open_=TUNE8, lowstrings=(0, 1), near=None, top=None,
         minstr=4, maxf=MAXF, strict_bass=True, limit=None):
    """Grips for `name` whose bass is on one of `lowstrings` (0 = string 8, 1 = string 7).
    near: a fret to stay close to.  top: pitch class wanted as the highest note."""
    c = CH.read(name)
    if not c:
        return []
    n = len(open_)
    out, seen = [], set()
    for p in range(0, maxf + 1):
        hi = p + reach(max(p, 1))
        opts = []
        for i in range(n):
            o = [-1]
            for fr in ([0] if p > 0 else []) + list(range(p, min(hi, maxf) + 1)):
                if (open_[i] + fr) % 12 in c['all']:
                    o.append(fr)
            opts.append(sorted(set(o)))
        for f in itertools.product(*opts):
            f = list(f)
            s = sounding(f)
            if len(s) < minstr or s[0] not in lowstrings:
                continue
            h = held(f)
            if h and min(h) != p:
                continue                      # count each shape once, at its own position
            if (open_[s[0]] + f[s[0]]) % 12 != c['bass'] and strict_bass:
                continue
            if not c['need'] <= pcs(f, open_):
                continue
            if top is not None and (open_[s[-1]] + f[s[-1]]) % 12 != top:
                continue
            if not playable(f):
                continue
            k = tuple(f)
            if k in seen:
                continue
            seen.add(k)
            out.append(f)
    out.sort(key=lambda f: score(f, open_, near))
    return out[:limit] if limit else out


def score(f, open_=TUNE8, near=None):
    g, ab = gaps(f)
    h = held(f)
    p = min(h) if h else 0
    low = notes(f, open_)[0]
    return (g * 2 - ab * 1.5,                 # a hole in the middle is the real problem
            -len(sounding(f)),                # fuller is better
            fingers(f),
            abs(p - near) if near is not None else 0,
            low)                              # deeper bass wins ties


def fstr(f):
    big = any(x > 9 for x in f)
    return (' ' if big else '').join('x' if x < 0 else str(x) for x in f)


NM = CH.NAMES
def show(f, open_=TUNE8):
    out = []
    for i, x in enumerate(f):
        if x >= 0:
            m = open_[i] + x
            out.append('s%d/%d=%s%d' % (len(open_) - i, x, NM[m % 12], m // 12 - 1))
    h = held(f)
    return '%-22s  %s  [%d fingers, fret %s]' % (
        fstr(f), ' '.join(out), fingers(f), '%d-%d' % (min(h), max(h)) if h else 'open')
