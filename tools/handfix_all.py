"""Mend every grip on a song page the hand cannot hold - the arrangement, the chord
list, the move cards and the whole compendium - by holding the same notes another way.

Same pitches, same doublings, nearest the written position, the same strings where it
can: nothing about any song changes except what the hand is asked for. Where no grip
holds those exact notes, one note that is doubled elsewhere in the chord is left out
(never the bass, never the top). Each grip's own description is written again from the
shape that replaced it.

    python3 handfix_all.py [SLUG ...] [--fix]
"""
import sys, os, glob, json, itertools
sys.path.insert(0, '/home/claude/fret-finder/tools')
sys.path.insert(0, '/home/claude/tools')
import hand as Hd
from chords import label as chlabel

SONGS = '/home/claude/fret-finder/songs/'
T6 = [40, 45, 50, 55, 59, 64]
T8 = [33, 35, 40, 45, 50, 55, 59, 64]
_cache = {}


def tune(n):
    return T8 if n == 8 else T6


def pitches(f):
    OP = tune(len(f))
    return sorted(OP[i] + x for i, x in enumerate(f) if x >= 0)


def grips_for(want, n):
    OP = tune(n)
    key = (tuple(want), n)
    if key in _cache:
        return _cache[key]
    places = [[(i, m - OP[i]) for i in range(n) if 0 <= m - OP[i] <= 15] for m in want]
    out = []
    for combo in itertools.product(*places):
        used = [c[0] for c in combo]
        if len(set(used)) != len(used):
            continue
        g = [-1] * n
        for i, fr in combo:
            g[i] = fr
        if pitches(g) != sorted(want) or Hd.trouble(g):
            continue
        out.append(g)
    _cache[key] = out
    return out


def mend(f):
    """-> (grip, note left out or None) or (None, None)"""
    n = len(f)
    on = {i for i, x in enumerate(f) if x >= 0}
    fr = [x for x in f if x > 0]
    home = min(fr) if fr else 0

    def rank(g):
        gf = [x for x in g if x > 0]
        return (len({i for i, x in enumerate(g) if x >= 0} ^ on),
                abs((min(gf) if gf else 0) - home), Hd.fingers(g))
    def moved(g):
        gf = [x for x in g if x > 0]
        return abs((min(gf) if gf else 0) - home)

    same = grips_for(pitches(f), n)
    a = (min(same, key=rank), None) if same else None

    ps = pitches(f)
    b = None
    for k in range(1, len(ps) - 1):
        rest = ps[:k] + ps[k + 1:]
        if ps[k] % 12 not in {p % 12 for p in rest}:
            continue
        g = grips_for(rest, n)
        if not g:
            continue
        cand = min(g, key=rank)
        if b is None or rank(cand) < rank(b[0]):
            b = (cand, ps[k])

    # a chord offered at a spot on the neck has to stay near that spot: holding the
    # same notes somewhere else is no use if the hand has to travel five frets for
    # them. Where staying put means leaving out a note the chord already doubles,
    # that is the smaller change.
    for cand in (a, b):
        if cand and moved(cand[0]) <= 2:
            return cand
    both = [c for c in (a, b) if c]
    return min(both, key=lambda c: moved(c[0])) if both else (None, None)


# where a grip can be: the keys the pages keep one under. Anything else that happens
# to be six numbers long - a run's notes, a hit list, a row of beats - is not a grip
# and is never touched. `replaced` is the record of what each bar used to hold, and
# `studio` the record of what a revision checked: both are history and stay as written.
GRIP_KEYS = {'f', 'fs', 'pf', 'nf', 'grips', 'low'}
SKIP_KEYS = {'replaced', 'studio', 'items', 'hits', 'seq', 'thumb', 'mel',
             # the arrangement and the path printed under it are only ever changed by a
             # pass that also rebuilds the track, so that what he hears still matches
             'tracks', 'play'}


def _grip(v):
    return (isinstance(v, list) and len(v) in (6, 8)
            and all(isinstance(x, int) for x in v)
            and any(x > 0 for x in v) and all(-1 <= x <= 24 for x in v))


def _try(v, log, fix):
    """-> the mended grip, or None to leave it"""
    if not _grip(v) or not Hd.trouble(v):
        return None
    g, lost = mend(v)
    if not g or g == v:
        return None
    log.append((list(v), list(g), lost))
    return g if fix else None


def walk(o, fix, log, under=False):
    """every grip under a grip key, however deeply the lists are nested"""
    if isinstance(o, dict):
        for k, v in list(o.items()):
            if k in SKIP_KEYS:
                continue
            here = under or k in GRIP_KEYS
            g = _try(v, log, fix) if here else None
            if g is not None:
                o[k] = g
                _relabel(o, k, g)
            else:
                walk(v, fix, log, here)
    elif isinstance(o, list):
        for j, v in enumerate(o):
            g = _try(v, log, fix) if under else None
            if g is not None:
                o[j] = g
            else:
                walk(v, fix, log, under)


def _relabel(d, k, g):
    """the description beside a grip, written again from the shape that replaced it"""
    for lk in ('label', 'lab'):
        if lk in d and isinstance(d[lk], str) and len(g) == 6:
            d[lk] = chlabel(g)
            return


def page(path, fix):
    h = open(path, encoding='utf-8').read()
    log, parts = [], []
    i = h.find('const DATA = ')
    if i >= 0:
        i += len('const DATA = ')
        D, end = json.JSONDecoder().raw_decode(h[i:])
        walk(D, fix, log)
        parts.append((i, i + end, D))
    t = '<script id="cp-data" type="application/json">'
    a = h.find(t)
    if a >= 0:
        a += len(t)
        b = h.index('</script>', a)
        try:
            C = json.loads(h[a:b])
            walk(C, fix, log)
            parts.append((a, b, C))
        except Exception:
            pass
    if fix and log:
        for s, e, o in sorted(parts, reverse=True):
            j = json.dumps(o, ensure_ascii=False)
            assert '</' not in j
            h = h[:s] + j + h[e:]
        open(path, 'w', encoding='utf-8').write(h)
    return log


if __name__ == '__main__':
    fix = '--fix' in sys.argv
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    slugs = args or sorted(os.path.basename(os.path.dirname(x))
                           for x in glob.glob(SONGS + '*/index.html'))
    tot = done = left = 0
    for s in slugs:
        n = 0
        for f in ('index.html', 'eight.html'):
            p = os.path.join(SONGS, s, f)
            if not os.path.exists(p):
                continue
            log = page(p, fix)
            n += len(log)
            done += len(log)
        if n:
            print('%-36s %4d mended' % (s, n))
    print('\n%d grip(s) mended%s' % (done, ' and written' if fix else ''))
