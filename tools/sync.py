"""Where a page's printed path ("One path through the song", DATA.play) disagrees with
the arrangement it draws (tracks[].bars[].items). Two views of the same song: when they
drift, one of them is lying.

    python3 sync.py [SLUG ...]   [--fix]
"""
import sys, os, glob, json, re
sys.path.insert(0, '/home/claude/low8'); sys.path.insert(0, '/home/claude/fret-finder/tools')
import hand as Hd
SONGS = '/home/claude/fret-finder/songs/'


def data(path):
    h = open(path, encoding='utf-8').read()
    i = h.index('const DATA = ') + len('const DATA = ')
    D, end = json.JSONDecoder().raw_decode(h[i:])
    return h, D, i, i + end


def arrangement(D):
    """bar label -> [(chord name, grip)] of the chords the page draws"""
    out = {}
    for t in (D.get('tracks') or [])[:1]:
        for b in t.get('bars') or []:
            # every item the printed path shows a diagram for, in order: chords and
            # runs alike, so the two lists line up. A run's footprint is not a grip
            # anyone holds, so it is listed and skipped.
            g = []
            for it in (b.get('items') or []):
                if not isinstance(it, list) or len(it) < 2:
                    continue
                if it[0] in ('C', 'K', 'T') and len(it) > 2 and isinstance(it[2], list) and it[2]:
                    g.append((str(it[1]), list(it[2])))
                elif it[0] in ('R', 'P', 'Y'):
                    g.append((None, None))
            if g:
                out[str(b.get('label'))] = g
    return out


def same(a, b):
    """chord names as the two views spell them"""
    n = lambda x: re.sub(r'[\u266d\u266f\s]', lambda m: {'\u266d': 'b', '\u266f': '#'}.get(m.group(), ''), str(x))
    return n(a) == n(b)


def check(path, fix=False):
    h, D, a, b = data(path)
    arr = arrangement(D)
    bad = []
    for part in D.get('play') or []:
        for pb in part.get('bars') or []:
            lab = str(pb.get('n'))
            fs = pb.get('fs')
            if not fs or lab not in arr:
                continue
            want = arr[lab]
            names = [x for x in re.split(r'\s{2,}', (pb.get('c') or '').strip()) if x]
            for k, f in enumerate(fs):
                if k >= len(want) or k >= len(names):
                    continue
                if want[k][0] is None:
                    continue                       # a run, not a chord to hold
                if not same(names[k], want[k][0]):
                    continue                       # a different chord: not the same spot
                if list(f) != want[k][1]:
                    bad.append((lab, names[k], k, list(f), want[k][1]))
                    if fix:
                        pb['fs'][k] = list(want[k][1])
    if fix and bad:
        open(path, 'w', encoding='utf-8').write(
            h[:a] + json.dumps(D, ensure_ascii=False) + h[b:])
    return bad


if __name__ == '__main__':
    fix = '--fix' in sys.argv
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    slugs = args or sorted(os.path.basename(os.path.dirname(p))
                           for p in glob.glob(SONGS + '*/index.html'))
    tot = 0
    for s in slugs:
        for file in ('index.html', 'eight.html'):
            p = SONGS + s + '/' + file
            if not os.path.exists(p):
                continue
            try:
                bad = check(p, fix)
            except Exception:
                continue
            if not bad:
                continue
            tot += len(bad)
            print('%s%s' % (s, ' (8 strings)' if file == 'eight.html' else ''))
            for lab, c, k, f, w in bad[:6]:
                print('   bar %-5s %-16s printed %-18s (%d fingers)  drawn %-18s (%d fingers)'
                      % (lab, (c or '')[:16], Hd.fstr(f), Hd.fingers(f), Hd.fstr(w), Hd.fingers(w)))
            if len(bad) > 6:
                print('   ... %d more' % (len(bad) - 6))
    print('\n%d place(s) where the printed path and the arrangement disagree%s'
          % (tot, ' (now matched)' if fix else ''))
