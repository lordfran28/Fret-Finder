"""Did any re-voicing change what a chord IS? For every grip on every page that sits
next to a chord name, check its notes are notes that chord names, and that the notes
that make it that chord are all there. A page that calls a shape G minor and draws G
major is worse than a page with an awkward shape.
"""
import sys, os, glob, json
sys.path.insert(0, '/home/claude/fret-finder/tools')
import chordspec as CH, hand as Hd
T = {6: [40, 45, 50, 55, 59, 64], 8: [33, 35, 40, 45, 50, 55, 59, 64]}
SONGS = '/home/claude/fret-finder/songs/'


def pcs(f):
    OP = T[len(f)]
    return {(OP[i] + x) % 12 for i, x in enumerate(f) if x >= 0}


def pairs(o, name=None):
    """(chord name, grip) wherever the two sit together"""
    if isinstance(o, dict):
        nm = o.get('name') or o.get('c')
        nm = nm if isinstance(nm, str) else name
        for k, v in o.items():
            if k in ('f',) and isinstance(v, list) and len(v) in (6, 8) \
                    and all(isinstance(x, int) for x in v) and any(x >= 0 for x in v):
                yield nm, v
            else:
                yield from pairs(v, nm)
    elif isinstance(o, list):
        for v in o:
            yield from pairs(v, name)


def blocks(path):
    h = open(path, encoding='utf-8').read()
    out = []
    i = h.find('const DATA = ')
    if i >= 0:
        out.append(json.JSONDecoder().raw_decode(h[i + len('const DATA = '):])[0])
    t = '<script id="cp-data" type="application/json">'
    a = h.find(t)
    if a >= 0:
        a += len(t)
        try:
            out.append(json.loads(h[a:h.index('</script>', a)]))
        except Exception:
            pass
    return out


if __name__ == '__main__':
    slugs = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(x))
                                   for x in glob.glob(SONGS + '*/index.html'))
    bad = 0
    for s in slugs:
        seen = set()
        for f in ('index.html', 'eight.html'):
            p = os.path.join(SONGS, s, f)
            if not os.path.exists(p):
                continue
            for D in blocks(p):
                for nm, g in pairs(D):
                    if not nm:
                        continue
                    c = CH.read(nm)
                    if not c:
                        continue
                    if sum(1 for x in g if x >= 0) < 3:
                        continue                     # one or two notes: not a chord to judge
                    got = pcs(g)
                    extra = got - c['all']
                    missing = c['need'] - got
                    if not extra and not missing:
                        continue
                    k = (nm, tuple(g))
                    if k in seen:
                        continue
                    seen.add(k)
                    bad += 1
                    if bad <= 24:
                        print('   %-30s %-13s %-18s %s%s'
                              % (s, nm, Hd.fstr(g),
                                 ('notes it does not name: ' + ' '.join(CH.NAMES[x] for x in sorted(extra))) if extra else '',
                                 ('  missing: ' + ' '.join(CH.NAMES[x] for x in sorted(missing))) if missing else ''))
    print('\n%d grip(s) that do not match the chord beside them' % bad)
