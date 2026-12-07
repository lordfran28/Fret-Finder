"""Every grip anywhere on a song page the hand cannot hold - not only the arrangement
but the chord list, the move cards, the play-along path and the compendium's options,
since he plays from all of them.

    python3 handcheck_all.py [SLUG ...]
"""
import sys, os, glob, json
sys.path.insert(0, '/home/claude/fret-finder/tools')
import hand as Hd
SONGS = '/home/claude/fret-finder/songs/'


def pages(slug):
    for f in ('index.html', 'eight.html'):
        p = os.path.join(SONGS, slug, f)
        if os.path.exists(p):
            yield f, p


def blocks(path):
    h = open(path, encoding='utf-8').read()
    out = {}
    i = h.find('const DATA = ')
    if i >= 0:
        i += len('const DATA = ')
        out['DATA'] = json.JSONDecoder().raw_decode(h[i:])[0]
    t = '<script id="cp-data" type="application/json">'
    a = h.find(t)
    if a >= 0:
        a += len(t)
        try:
            out['cp'] = json.loads(h[a:h.index('</script>', a)])
        except Exception:
            pass
    return out


def walk(o, where='', n=0):
    """every 6- or 8-long list of frets anywhere in the structure, with its path"""
    if isinstance(o, dict):
        for k, v in o.items():
            for x in walk(v, where + '/' + str(k)):
                yield x
    elif isinstance(o, list):
        if o and len(o) in (6, 8) and all(isinstance(x, int) for x in o) \
                and any(x >= 0 for x in o) and all(-1 <= x <= 24 for x in o) \
                and any(x > 0 for x in o):
            yield where, o
        for j, v in enumerate(o):
            for x in walk(v, where + '[%d]' % j):
                yield x


def check(slug):
    bad = {}
    for f, p in pages(slug):
        for name, D in blocks(p).items():
            for where, g in walk(D):
                t = Hd.trouble(g)
                if not t:
                    continue
                k = (f, tuple(g), ', '.join(t))
                bad.setdefault(k, set()).add(where.split('[')[0] + ' ' + name)
    return bad


if __name__ == '__main__':
    slugs = sys.argv[1:] or sorted(os.path.basename(os.path.dirname(x))
                                   for x in glob.glob(SONGS + '*/index.html'))
    tot = 0
    for s in slugs:
        b = check(s)
        if not b:
            continue
        print(s)
        for (f, g, why), wh in sorted(b.items()):
            tot += 1
            print('   %-11s %-20s %-22s %s' % (f.replace('.html', ''), Hd.fstr(list(g)), why,
                                               '; '.join(sorted(wh))[:70]))
        print()
    print('%d unholdable grip(s) anywhere on the pages' % tot)
