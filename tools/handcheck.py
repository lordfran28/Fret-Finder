"""Every chord on the shelf the hand cannot hold.

Two things only: more than four fingers (a barre counts as one, and a barre cannot lie
across an open string that has to ring), and a stretch wider than the hand reaches at
that height on the neck. Reads both page templates, six strings and eight.

    python3 handcheck.py            every song
    python3 handcheck.py SLUG ...
"""
import sys, os, glob, json, re
sys.path.insert(0, '/home/claude/low8')
import readpage
import hand as Hd

SONGS = '/home/claude/fret-finder/songs/'
T6 = [40, 45, 50, 55, 59, 64]
T8 = [33, 35, 40, 45, 50, 55, 59, 64]


def _old_fingers(f):
    pressed = [(i, x) for i, x in enumerate(f) if isinstance(x, int) and x > 0]
    if not pressed:
        return 0
    n, saves = len(pressed), []
    for fr in sorted({x for _, x in pressed}):
        idx = [i for i, x in pressed if x == fr]
        run = [idx[0]]
        for a, b in zip(idx, idx[1:]):
            if all(f[k] < 0 or f[k] >= fr for k in range(a + 1, b)):
                run.append(b)
            else:
                if len(run) > 1:
                    saves.append(len(run) - 1)
                run = [b]
        if len(run) > 1:
            saves.append(len(run) - 1)
    saves.sort(reverse=True)
    return n - sum(saves[:2])




fingers = Hd.fingers
reach = Hd.reach
trouble = Hd.trouble


def fstr(f):
    big = any(isinstance(x, int) and x > 9 for x in f)
    return (' ' if big else '').join('x' if x < 0 else str(x) for x in f)


def check(slug, file):
    h, D, _ = readpage.data(slug, file)
    seen, out = {}, []
    for c in readpage.chords(D):
        t = trouble(c['f'])
        if not t:
            continue
        k = tuple(c['f'])
        if k in seen:
            seen[k]['bars'].append(c['bar'])
            continue
        seen[k] = dict(bar=c['bar'], bars=[c['bar']], name=c['name'], f=c['f'], why=t)
        out.append(seen[k])
    return out


if __name__ == '__main__':
    slugs = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(p))
                                   for p in glob.glob(SONGS + '*/index.html'))
    tot = 0
    for s in slugs:
        for file in ('index.html', 'eight.html'):
            if not os.path.exists(os.path.join(SONGS, s, file)):
                continue
            try:
                r = check(s, file)
            except Exception:
                continue
            if not r:
                continue
            tot += sum(len(x['bars']) for x in r)
            print('%s  %s' % (s, '(8 strings)' if file == 'eight.html' else ''))
            for x in r:
                print('   %-12s %-22s %-18s bars %s'
                      % (x['name'], fstr(x['f']), ', '.join(x['why']),
                         ', '.join(str(b) for b in x['bars'][:8])
                         + (' ...' if len(x['bars']) > 8 else '')))
    print('\n%d chord placings the hand cannot hold' % tot)
