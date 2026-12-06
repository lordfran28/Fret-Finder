"""What the hand is asked to do on an 8-string page, bar by bar.
(Run it after any change to the 8-string pages: python3 tools/eight_check.py)

Three things the owner has called out: chords no hand can hold, jumps up and
down the neck inside a beat, and "runs" that are one note in a diagram of
their own. This reads a page's own data and prints every one of them.

    python3 audit8.py [SLUG ...]        (no slug: every song with eight.html)
"""
import sys, os, re, json, glob
sys.path.insert(0, '/home/claude/tools')
import pagejson

SONGS = '/home/claude/fret-finder/songs/'
TUN = [33, 35, 40, 45, 50, 55, 59, 64]


def held(f):
    """(frets pressed, lowest, highest) of a grip."""
    fr = [x for x in f if isinstance(x, int) and x > 0]
    return fr, (min(fr) if fr else 0), (max(fr) if fr else 0)


def fingers(f):
    """How many fingers a grip needs. A finger can lie across several strings at
    one fret (a barre) as long as no string it crosses needs a lower fret; at
    most two of the four fingers do that."""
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


def reach(lo):
    """How many frets apart the hand can hold at that height on the neck:
    four frets below the 5th (a span of 3), five from the 5th up (a span of 4)."""
    return 4 if lo >= 5 else 3


def grip_trouble(f):
    fr, lo, hi = held(f)
    if not fr:
        return None
    if hi - lo > reach(lo):
        return 'spans %d frets at the %dth (%d is the most there)' % (hi - lo, lo, reach(lo))
    n = fingers(f)
    if n > 4:
        return 'needs %d fingers' % n
    return None


def place(it):
    """(lowest fret, highest fret) the hand must cover for this item, or None."""
    if it[0] in ('C', 'K', 'T') and isinstance(it[2], list):
        fr, lo, hi = held(it[2])
        return (lo, hi) if fr else None
    if it[0] == 'R':
        fr = [f for _, f in it[1] if f > 0]
        return (min(fr), max(fr)) if fr else None
    if it[0] == 'P':
        fr = [f for pr in it[1] for _, f in pr if f > 0]
        return (min(fr), max(fr)) if fr else None
    if it[0] == 'X':
        fr = [f for _, f in it[1] if f > 0]
        return (min(fr), max(fr)) if fr else None
    return None


def num(x):
    return x if isinstance(x, (int, float)) else 0


def beats(it):
    if it[0] in ('C', 'T'):
        return num(it[3]) if len(it) > 3 else 0
    if it[0] == 'K':
        return sum(num(h[0]) for h in it[3]) if len(it) > 3 and isinstance(it[3], list) else 0
    if it[0] in ('R', 'P'):
        return sum(num(x) for x in it[2]) if len(it) > 2 and isinstance(it[2], list) else 0
    if it[0] == 'W':
        return num(it[1])
    if it[0] == 'X':
        return num(it[2]) if len(it) > 2 else 0
    if it[0] == 'Y':
        return sum(num(x) for x in it[3]) if len(it) > 3 and isinstance(it[3], list) else 0
    return 0


def audit(slug, quiet=False):
    path = SONGS + slug + '/eight.html'
    if not os.path.exists(path):
        return []
    h = open(path).read()
    try:
        D, C, _, _ = pagejson.split(h)
    except ValueError:
        m = re.search(r'\bDATA\s*=\s*(\{)', h)
        if not m:
            print('== %s: no data on the page' % slug)
            return []
        D, _ = json.JSONDecoder().raw_decode(h[m.start(1):])
    out = []
    for T in D['tracks']:
        flow = []            # (bar label, item, place, beats)
        for b in T['bars']:
            for it in b.get('items') or []:
                flow.append((b['label'], it, place(it), beats(it)))
        for i, (lab, it, pl, bt) in enumerate(flow):
            if it[0] in ('C', 'K', 'T') and isinstance(it[2], list):
                t = grip_trouble(it[2])
                if t:
                    out.append((lab, 'grip', '%s %s: %s' % (it[1], fstr(it[2]), t)))
            if it[0] == 'R':
                if len(it[1]) < 3:
                    out.append((lab, 'short run', '%d note%s: %s' %
                                (len(it[1]), '' if len(it[1]) == 1 else 's', it[1])))
                fr = [f for _, f in it[1] if f > 0]
                if fr and max(fr) - min(fr) > reach(min(fr)) + 1:
                    out.append((lab, 'wide run', 'frets %d to %d' % (min(fr), max(fr))))
            # the jump: where must the hand be next, and how long has it got
            if pl is None:
                continue
            for j in range(i + 1, min(i + 3, len(flow))):
                lab2, it2, pl2, bt2 = flow[j]
                if pl2 is None:
                    continue
                gap = bt if j == i + 1 else bt + flow[i + 1][3]
                move = max(abs(pl2[0] - pl[0]), abs(pl2[1] - pl[1]))
                if move >= 5 and gap <= 0.5:
                    out.append((lab, 'jump', 'frets %s to %s with %g beat%s to do it (%s to %s)'
                                % (pl, pl2, gap, '' if gap == 1 else 's',
                                   kindname(it), kindname(it2))))
                break
    if not quiet:
        print('== %s: %d' % (slug, len(out)))
        for lab, kind, msg in out:
            print('   bar %-4s %-10s %s' % (lab, kind, msg))
    return out


def kindname(it):
    return {'C': 'chord %s' % it[1], 'K': 'chord %s' % it[1], 'T': 'tremolo %s' % it[1],
            'R': 'run', 'P': 'two voices', 'X': 'bass note'}.get(it[0], it[0])


def fstr(f):
    return ' '.join('x' if x < 0 else str(x) for x in f)


if __name__ == '__main__':
    args = sys.argv[1:]
    if not args:
        args = sorted(os.path.basename(os.path.dirname(p))
                      for p in glob.glob(SONGS + '*/eight.html'))
    tot = 0
    for s in args:
        tot += len(audit(s))
    print('\n%d things to look at across %d songs' % (tot, len(args)))
