"""The chord atlas at the foot of a song page lists each chord in several places on the
neck. Where one of those shapes needs five fingers or a stretch no hand has, the atlas
is simply wrong: its job is "this chord, here", so the fix is another voicing of the
same chord in the same place. Same bass string, same part of the neck, as full as the
hand allows, and its line rewritten from the new shape.

    python3 atlasfix.py [SLUG ...] [--fix]
"""
import sys, os, glob, json, itertools
sys.path.insert(0, '/home/claude/fret-finder/tools')
sys.path.insert(0, '/home/claude/tools')
import hand as Hd
import chordspec as CH
from chords import label as chlabel

SONGS = '/home/claude/fret-finder/songs/'
T6 = [40, 45, 50, 55, 59, 64]


def pos(f):
    h = [x for x in f if x > 0]
    return min(h) if h else 0


def voicings(name, want_pos, bass_str, nmin):
    c = CH.read(name)
    if not c:
        return []
    out = []
    for p in range(max(0, want_pos - 1), want_pos + 2):
        hi = p + Hd.reach(max(p, 1))
        opts = []
        for i in range(6):
            o = [-1]
            for fr in ([0] if p > 0 else []) + list(range(p, hi + 1)):
                if (T6[i] + fr) % 12 in c['all']:
                    o.append(fr)
            opts.append(sorted(set(o)))
        for f in itertools.product(*opts):
            f = list(f)
            on = [i for i, x in enumerate(f) if x >= 0]
            if len(on) < nmin or on[0] != bass_str:
                continue
            h = [x for x in f if x > 0]
            if h and min(h) != p:
                continue
            if (T6[on[0]] + f[on[0]]) % 12 != c['bass']:
                continue
            pcs = {(T6[i] + x) % 12 for i, x in enumerate(f) if x >= 0}
            if not c['need'] <= pcs:
                continue
            inner = sum(1 for s in range(on[0], on[-1]) if f[s] < 0)
            if inner > 1 or Hd.trouble(f):
                continue
            out.append((inner, -len(on), Hd.fingers(f), abs(p - want_pos), f))
    out.sort()
    return [x[4] for x in out]


def page(path, fix):
    h = open(path, encoding='utf-8').read()
    t = '<script id="cp-data" type="application/json">'
    a = h.find(t)
    if a < 0:
        return []
    a += len(t)
    b = h.index('</script>', a)
    try:
        C = json.loads(h[a:b])
    except Exception:
        return []
    log = []
    for entry in C.get('atlas') or []:
        nm = entry.get('name')
        # the atlas shows one chord in several places, so a replacement must not be a
        # shape the entry already lists somewhere else
        used = {tuple(g['f']) for g in (entry.get('grips') or [])
                if isinstance(g.get('f'), list)}
        for g in entry.get('grips') or []:
            f = g.get('f')
            if not isinstance(f, list) or len(f) != 6 or not Hd.trouble(f):
                continue
            on = [i for i, x in enumerate(f) if x >= 0]
            cand = [c for c in voicings(nm, pos(f), on[0], max(3, len(on) - 1))
                    if tuple(c) not in used]
            if not cand:
                # nothing of this chord fits where it was written: a little further
                # along the neck, or a note thinner, beats a shape no hand can take
                for away in (0, 2, 3, 4):
                    for p2 in ({pos(f)} if not away else {pos(f) - away, pos(f) + away}):
                        if p2 < 0:
                            continue
                        cand = [c for c in voicings(nm, p2, on[0], 3) if tuple(c) not in used]
                        if cand:
                            break
                    if cand:
                        break
            if not cand:
                for st in range(6):
                    cand = [c for c in voicings(nm, pos(f), st, 3) if tuple(c) not in used]
                    if cand:
                        break
            if not cand:
                continue
            new = cand[0]
            used.discard(tuple(f)); used.add(tuple(new))
            log.append((nm, list(f), list(new)))
            if fix:
                g['f'] = new
                g['lab'] = chlabel(new)
    if fix and log:
        j = json.dumps(C, ensure_ascii=False)
        assert '</' not in j
        open(path, 'w', encoding='utf-8').write(h[:a] + j + h[b:])
    return log


if __name__ == '__main__':
    fix = '--fix' in sys.argv
    args = [x for x in sys.argv[1:] if not x.startswith('--')]
    slugs = args or sorted(os.path.basename(os.path.dirname(x))
                           for x in glob.glob(SONGS + '*/index.html'))
    tot = 0
    for s in slugs:
        n = 0
        for f in ('index.html', 'eight.html'):
            p = os.path.join(SONGS, s, f)
            if os.path.exists(p):
                log = page(p, fix)
                n += len(log)
                if not fix and log and n <= 3:
                    for nm, a, b in log[:2]:
                        print('   %-34s %-12s %-14s -> %-14s' % (s, nm, Hd.fstr(a), Hd.fstr(b)))
        tot += n
    print('\n%d atlas shape(s) replaced%s' % (tot, ' and written' if fix else ''))
