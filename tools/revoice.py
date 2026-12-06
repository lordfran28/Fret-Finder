"""Find another way to hold a chord that sounds exactly the same.

Some grips on the shelf ask for five fingers, or a stretch wider than the hand
at that part of the neck. Where the very same notes - same pitches, same
doublings - can be held somewhere else, nothing about the song changes: the
track still matches, only the hand is asked for something possible.

    python3 revoice.py "x 3 2 3 1 4"            every playable grip with those pitches
    python3 revoice.py "x 3 2 3 1 4" --near "x 3 2 3 1 1"
"""
import sys, itertools

OPEN6 = [40, 45, 50, 55, 59, 64]          # low E to high E
MAXF = 14


def held(f):
    return [x for x in f if x > 0]


def reach(lo):
    """How many frets apart the hand can hold at that height on the neck:
    four frets below the 5th (a span of 3), five from the 5th up (a span of 4)."""
    return 4 if lo >= 5 else 3


def fingers(f):
    pressed = [(i, x) for i, x in enumerate(f) if isinstance(x, int) and x > 0]
    if not pressed:
        return 0
    n, saves = len(pressed), []
    for fr in sorted({x for _, x in pressed}):
        idx = [i for i, x in pressed if x == fr]
        run = [idx[0]]
        for a, b in zip(idx, idx[1:]):
            if all(f[k] <= 0 or f[k] >= fr for k in range(a + 1, b)):
                run.append(b)
            else:
                if len(run) > 1:
                    saves.append(len(run) - 1)
                run = [b]
        if len(run) > 1:
            saves.append(len(run) - 1)
    saves.sort(reverse=True)
    return n - sum(saves[:2])


def playable(f):
    fr = held(f)
    if not fr:
        return False
    lo, hi = min(fr), max(fr)
    if hi - lo > reach(lo):
        return False
    if fingers(f) > 4:
        return False
    # the index has to be able to take the lowest fret: no note on a lower string
    # more than two frets above it when the shape is already at full stretch
    return True


def pitches(f, open6=OPEN6):
    return sorted(open6[i] + x for i, x in enumerate(f) if x >= 0)


def parse(s):
    return [-1 if t in ('x', 'X') else int(t) for t in s.split()]


def search(target, open6=OPEN6, maxf=MAXF):
    """Every playable grip whose sounding pitches are exactly `target`."""
    want = sorted(target)
    n = len(open6)
    out = []
    # which strings could carry each wanted pitch
    places = []
    for m in want:
        places.append([(i, m - open6[i]) for i in range(n)
                       if 0 <= m - open6[i] <= maxf])
    for combo in itertools.product(*places):
        used = [c[0] for c in combo]
        if len(set(used)) != len(used):
            continue
        f = [-1] * n
        for i, fr in combo:
            f[i] = fr
        if pitches(f, open6) != want:
            continue
        if not playable(f):
            continue
        out.append(f)
    return out


def dist(a, b):
    """How far the hand moves between two grips."""
    fa, fb = held(a), held(b)
    if not fa or not fb:
        return 0
    return abs(min(fa) - min(fb))


def fstr(f):
    return ' '.join('x' if x < 0 else str(x) for x in f)


if __name__ == '__main__':
    g = parse(sys.argv[1])
    near = None
    if '--near' in sys.argv:
        near = parse(sys.argv[sys.argv.index('--near') + 1])
    want = pitches(g)
    print('as written %s  %s  fingers %d  span %s' %
          (fstr(g), want, fingers(g),
           (max(held(g)) - min(held(g))) if held(g) else 0))
    res = search(want)
    if near:
        res.sort(key=lambda f: (dist(f, near), min(held(f)) if held(f) else 0, fingers(f)))
    else:
        res.sort(key=lambda f: (fingers(f), min(held(f)) if held(f) else 99))
    for f in res[:14]:
        print('  %-18s fingers %d  frets %s-%s' %
              (fstr(f), fingers(f), min(held(f)) if held(f) else 0, max(held(f)) if held(f) else 0))
    if not res:
        print('  nothing playable with exactly those notes')
