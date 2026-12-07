"""Every run on the shelf, measured against the hand.

A run is played note by note, so it does not have to be held all at once - but it is
drawn as ONE diagram, and the hand has to be able to play it without shifting inside
that diagram. His rule: one diagram, two where it crosses a position. So a run whose
notes are spread wider than the hand reaches there is either drawn wrong or fingered
wrong.

    python3 runcheck.py [SLUG ...]
"""
import sys, os, glob, json
sys.path.insert(0, '/home/claude/fret-finder/tools')
import hand as Hd
SONGS = '/home/claude/fret-finder/songs/'


def runs(D):
    for t in (D.get('tracks') or []):
        for b in t.get('bars') or []:
            for it in b.get('items') or []:
                if isinstance(it, list) and it and it[0] in ('R', 'P') and isinstance(it[1], list):
                    yield t.get('key', 'full'), b.get('label'), it


def notes_of(it):
    out = []
    for n in it[1]:
        if isinstance(n, list) and len(n) == 2 and all(isinstance(x, int) for x in n):
            out.append(tuple(n))
        elif isinstance(n, list):
            for m in n:
                if isinstance(m, list) and len(m) == 2 and all(isinstance(x, int) for x in m):
                    out.append(tuple(m))
    return out


def check(path):
    h = open(path, encoding='utf-8').read()
    i = h.find('const DATA = ')
    if i < 0:
        return []
    D = json.JSONDecoder().raw_decode(h[i + len('const DATA = '):])[0]
    out = []
    for key, lab, it in runs(D):
        ns = notes_of(it)
        fr = [f for _, f in ns if f > 0]
        if not fr:
            continue
        lo, hi = min(fr), max(fr)
        span = hi - lo
        lim = Hd.reach(lo)
        if span > lim:
            out.append((lab, it[3] if len(it) > 3 and isinstance(it[3], str) else '',
                        len(ns), lo, hi, span, lim))
    return out


if __name__ == '__main__':
    slugs = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(x))
                                   for x in glob.glob(SONGS + '*/index.html'))
    tot = nruns = 0
    for s in slugs:
        for f in ('index.html', 'eight.html'):
            p = os.path.join(SONGS, s, f)
            if not os.path.exists(p):
                continue
            r = check(p)
            h = open(p, encoding='utf-8').read()
            i = h.find('const DATA = ')
            if i >= 0:
                D = json.JSONDecoder().raw_decode(h[i + len('const DATA = '):])[0]
                nruns += sum(1 for _ in runs(D))
            if not r:
                continue
            tot += len(r)
            print('%s%s' % (s, ' (8 strings)' if f == 'eight.html' else ''))
            for lab, nm, n, lo, hi, span, lim in r[:6]:
                print('   bar %-5s %-12s %d notes, frets %d-%d (%d apart, the hand reaches %d there)'
                      % (lab, nm[:12], n, lo, hi, span, lim))
            if len(r) > 6:
                print('   ... %d more' % (len(r) - 6))
    print('\n%d run(s) spread wider than the hand, of %d runs' % (tot, nruns))
