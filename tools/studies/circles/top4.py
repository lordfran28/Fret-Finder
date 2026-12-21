import itertools, sys
from grips import *
def top4(name, lo=1, hi=15):
    want = set(pcs(name)); out = []
    for fs in itertools.product(range(lo, hi + 1), repeat=4):
        if max(fs) - min(fs) > 3: continue
        f = [X, X] + list(fs); ns = notes(f)
        if sorted(m % 12 for m in ns) != sorted(want): continue
        if hand.trouble(f): continue
        out.append(f)
    return out
def path(seq, start_near):
    opts = [top4(n) for n in seq]
    INF = 1e9
    cost = [{tuple(f): abs(min(f[2:]) - start_near) * 0.5 for f in opts[0]}]
    back = [{}]
    for k in range(1, len(seq)):
        c, b = {}, {}
        for f in opts[k]:
            best = (INF, None)
            for g, cg in cost[-1].items():
                mv = sum(abs(a - bb) for a, bb in zip(notes(list(g)), notes(f)))     # how far the four voices move
                pos = abs(min(f[2:]) - min(g[2:]))
                v = cg + mv + 2 * pos
                if v < best[0]: best = (v, g)
            c[tuple(f)] = best[0]; b[tuple(f)] = best[1]
        cost.append(c); back.append(b)
    # end on the same chord as the start, near where it began
    last = min(cost[-1], key=lambda g: cost[-1][g])
    res = [last]
    for k in range(len(seq) - 1, 0, -1): res.append(back[k][res[-1]])
    return [list(x) for x in res[::-1]]
NM = 'C C# D Eb E F F# G Ab A Bb B'.split()
if __name__ == '__main__':
    fifths = ['Gmaj7', 'Cmaj7', 'F#m7b5', 'Bm7', 'Em7', 'Am7', 'D7', 'Gmaj7']
    for near in (3, 7, 10):
        p = path(fifths, near)
        print('start near', near)
        for n, f in zip(fifths, p): print('  %-7s %-22s %s' % (n, f, ' '.join(NM[m % 12] + str(m // 12 - 1) for m in notes(f))))
