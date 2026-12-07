"""Every grip left on a page that no hand can hold, mended by holding the SAME CHORD in
the same place another way.

handfix_all.py keeps the exact notes, which is right for the arrangement. What is left
after it are grips whose notes cannot be held anywhere - a five-note shape spread over
five frets, say. Those all sit in the reference material: the chord list, the chord
options, the whole-part rewrites, the move cards. There the point is the chord, not
one particular doubling, so the fix is another voicing of it: same bass string, same
part of the neck, as full as the hand can hold, with its line rewritten.

    python3 voicefix.py [SLUG ...] [--fix]
"""
import sys, os, glob, json
sys.path.insert(0, '/home/claude/fret-finder/tools')
sys.path.insert(0, '/home/claude/tools')
import hand as Hd
from atlasfix import voicings, pos
from chords import label as chlabel

SONGS = '/home/claude/fret-finder/songs/'


def fix_one(f, name, used):
    if not isinstance(f, list) or len(f) != 6 or not Hd.trouble(f) or not name:
        return None
    on = [i for i, x in enumerate(f) if x >= 0]
    cand = [c for c in voicings(str(name), pos(f), on[0], max(3, len(on) - 1))
            if tuple(c) not in used]
    if not cand:
        # nothing of this chord fits where it was written: look further along the neck,
        # and let it be a note thinner, rather than leave a shape no hand can take
        for away in (2, 3, 4):
            for p2 in (pos(f) - away, pos(f) + away):
                if p2 < 0:
                    continue
                cand = [c for c in voicings(str(name), p2, on[0], 3) if tuple(c) not in used]
                if cand:
                    break
            if cand:
                break
    if not cand:
        for st in range(6):
            cand = [c for c in voicings(str(name), pos(f), st, 3) if tuple(c) not in used]
            if cand:
                break
    if not cand:
        return None
    used.add(tuple(cand[0]))
    return cand[0]


def page(path, fix):
    h = open(path, encoding='utf-8').read()
    log = []
    i = h.find('const DATA = ')
    D = Dspan = None
    if i >= 0:
        i += len('const DATA = ')
        D, end = json.JSONDecoder().raw_decode(h[i:])
        Dspan = (i, i + end)
    t = '<script id="cp-data" type="application/json">'
    a = h.find(t)
    C = Cspan = None
    if a >= 0:
        a += len(t)
        b = h.index('</script>', a)
        try:
            C = json.loads(h[a:b]); Cspan = (a, b)
        except Exception:
            C = None

    def put(holder, key, name, used, where):
        g = fix_one(holder.get(key) if isinstance(holder, dict) else holder[key], name, used)
        if g is None:
            return
        old = list(holder[key])
        log.append((where, str(name), old, list(g)))
        if fix:
            holder[key] = g
            if isinstance(holder, dict):
                for lk in ('label', 'lab'):
                    if lk in holder and isinstance(holder[lk], str):
                        holder[lk] = chlabel(g)
                        break

    if D:
        for c in D.get('chords') or []:
            used = {tuple(x['f']) for x in (c.get('grips') or []) if isinstance(x.get('f'), list)}
            for gr in c.get('grips') or []:
                put(gr, 'f', gr.get('name') or c.get('name'), used, 'chord list')
        for mv in D.get('moves') or []:
            for st in mv.get('steps') or []:
                if st.get('k') == 'chord':
                    put(st, 'f', st.get('name'), set(), 'move card')
    if C:
        for row in C.get('opts') or []:
            for o in row.get('opts') or []:
                ch, fs = o.get('ch'), o.get('f')
                if not (isinstance(ch, list) and isinstance(fs, list)):
                    continue
                for k in range(min(len(ch), len(fs))):
                    nm = ch[k][0] if isinstance(ch[k], list) else ch[k]
                    g = fix_one(fs[k], nm, set())
                    if g is None:
                        continue
                    log.append(('chord option', str(nm), list(fs[k]), list(g)))
                    if fix:
                        fs[k] = g
                        if isinstance(o.get('lab'), list) and k < len(o['lab']):
                            o['lab'][k] = chlabel(g)
        for key, where in (('progs', 'part rewrite'), ('ie', 'interlude'), ('lines', 'line'),
                           ('fills', 'fill')):
            for row in C.get(key) or []:
                for bar in (row.get('chords') or []):
                    if not isinstance(bar, list):
                        continue
                    for c in bar:
                        if isinstance(c, dict):
                            put(c, 'f', c.get('c') or c.get('name'), set(), where)
                if isinstance(row.get('f'), list):
                    put(row, 'f', row.get('c') or row.get('name'), set(), where)

    if fix and log:
        for span, obj in sorted([x for x in ((Dspan, D), (Cspan, C)) if x[0]], reverse=True):
            j = json.dumps(obj, ensure_ascii=False)
            assert '</' not in j
            h = h[:span[0]] + j + h[span[1]:]
        open(path, 'w', encoding='utf-8').write(h)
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
            if not os.path.exists(p):
                continue
            log = page(p, fix)
            n += len(log)
            if not fix:
                for w, nm, a, b in log[:2]:
                    print('   %-30s %-13s %-10s %-13s -> %-13s' % (s, w, nm, Hd.fstr(a), Hd.fstr(b)))
        tot += n
    print('\n%d grip(s) re-voiced%s' % (tot, ' and written' if fix else ''))
