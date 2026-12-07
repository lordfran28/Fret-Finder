"""Runs that would be hard to read or to play.

A first version of this measured a run the way a chord is measured - every note inside
the hand's reach at once - and reported 171 of them as too wide. That was wrong, and
worth writing down so it is not repeated: a run is played one note at a time. The hand
shifts between notes, and a run that stays on one string is a slide, where the frets
mean nothing about reach. Half the runs on the shelf are on one string.

What is worth catching is a diagram whose dots are scattered so far apart that it stops
reading as one shape, and a run of one or two notes, which is not a run at all - his
words: "sometimes you have random diagrams with a single note on it and you call that a
run... it's confusing and hard to read and I end up not incorporating it."

Natural harmonics are left alone: touched at the 12th and the 7th fret, they are nowhere
near each other and never were meant to be.

    python3 runcheck.py [SLUG ...]
"""
import sys, os, glob, json
SONGS = '/home/claude/fret-finder/songs/'
SCATTER = 7          # frets apart before one diagram stops reading as one shape


def runs(D):
    for t in (D.get('tracks') or []):
        for b in t.get('bars') or []:
            note = (b.get('note') or '')
            for it in b.get('items') or []:
                if isinstance(it, list) and it and it[0] == 'R' and isinstance(it[1], list):
                    yield b.get('label'), it, note


def notes_of(it):
    return [n for n in it[1]
            if isinstance(n, list) and len(n) == 2 and all(isinstance(x, int) for x in n)]


def check(path):
    h = open(path, encoding='utf-8').read()
    i = h.find('const DATA = ')
    if i < 0:
        return []
    D = json.JSONDecoder().raw_decode(h[i + len('const DATA = '):])[0]
    out = []
    for lab, it, note in runs(D):
        ns = notes_of(it)
        if not ns:
            continue
        if 'harmonic' in note.lower():
            continue
        if len(ns) < 3:
            out.append((lab, len(ns), 'only %d note%s: not a run' % (len(ns), '' if len(ns) == 1 else 's')))
            continue
        if len({s for s, _ in ns}) == 1:
            continue                                   # one string: a slide
        fr = [f for _, f in ns if f > 0]
        if fr and max(fr) - min(fr) > SCATTER:
            out.append((lab, len(ns), 'dots over %d frets (%d-%d)' % (max(fr) - min(fr), min(fr), max(fr))))
    return out


if __name__ == '__main__':
    slugs = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(x))
                                   for x in glob.glob(SONGS + '*/index.html'))
    tot = 0
    for s in slugs:
        for f in ('index.html', 'eight.html'):
            p = os.path.join(SONGS, s, f)
            if not os.path.exists(p):
                continue
            r = check(p)
            if not r:
                continue
            tot += len(r)
            print('%s%s' % (s, ' (8 strings)' if f == 'eight.html' else ''))
            for lab, n, why in r[:8]:
                print('   bar %-6s %s' % (lab, why))
            if len(r) > 8:
                print('   ... %d more' % (len(r) - 8))
    print('\n%d run(s) worth a look' % tot)
