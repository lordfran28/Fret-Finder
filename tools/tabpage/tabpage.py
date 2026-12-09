"""The classical section's tab page: the whole piece in tab, its rhythm under it, a diagram wherever the hand takes a new
shape, Back / Next / Play at 50, 75 or 100%. template.html is the Aguado Minuetto's page (classical/a098edc19baf),
word for word, drawing six strings or eight.

    page(notes, bars, tuning, meta) -> the page's HTML, ready for tools/classical.py add

notes: dicts with q (onset in beats from the start), d (length in beats), t and e (onset and end in seconds),
       s (string, 1 = high E; 7 and 8 the low B and A of an eight-string), f (fret), m (MIDI pitch),
       r ('t' tune, 'i' inner voice, 'b' bass), optional h (left-hand finger) and sl (index of the note a slur goes to).
bars:  [label, q of its start, its length in beats, t of its start] for every bar, then [None, q of the end, 0, t of the end].
tuning: open-string MIDI pitches, low to high (six or eight).
meta:  title, eyebrow, h1, lede, facts [(label, value)], more (HTML of the bottom section), store (localStorage key).
"""
import html as H
import json, os

HERE = os.path.dirname(os.path.abspath(__file__))


def span_ok(frets):
    """A hand position: four frets below the 5th fret, five from there up (CLAUDE.md, item 4)."""
    if not frets:
        return True
    lo, hi = min(frets), max(frets)
    return hi - lo <= (3 if lo < 5 else 4)


def shapes(notes):
    """A diagram wherever the hand has to take a new shape: the onsets are walked in order and a shape grows while
    its fretted notes stay inside one hand position; the first onset that doesn't fit starts the next."""
    ons = []
    for i, n in enumerate(notes):
        if not ons or abs(n['q'] - ons[-1]['q']) > 1e-6:
            ons.append({'q': n['q'], 'ix': []})
        ons[-1]['ix'].append(i)
    out, cur = [], None
    for o in ons:
        fr = [(notes[i]['s'], notes[i]['f']) for i in o['ix'] if notes[i]['f'] > 0]
        op = [notes[i]['s'] for i in o['ix'] if notes[i]['f'] == 0]
        if cur is not None and span_ok([f for _, f in cur['dots']] + [f for _, f in fr]):
            cur['dots'] |= set(fr); cur['opens'] |= set(op); cur['until'] = o['q']
            continue
        if not fr and cur is None:
            continue                                    # open strings before the first shape need no diagram
        if not fr:
            cur['opens'] |= set(op); cur['until'] = o['q']
            continue
        cur = {'q': o['q'], 'until': o['q'], 'dots': set(fr), 'opens': set(op)}
        out.append(cur)
    res = []
    for c in out:
        fs = [f for _, f in c['dots']]
        res.append({'q': round(c['q'], 6), 'until': round(c['until'], 6), 'lo': min(fs), 'hi': max(fs),
                    'dots': [[s, f, None] for s, f in sorted(c['dots'])], 'opens': sorted(c['opens'])})
    return res


def check(notes, tuning):
    """Every note sounds its pitch on its string and fret; no string holds two notes at once."""
    NS = len(tuning)
    for n in notes:
        assert 1 <= n['s'] <= NS, n
        assert tuning[NS - n['s']] + n['f'] == n['m'], ('wrong pitch', n)
    for a in notes:
        for b in notes:
            if a is not b and a['s'] == b['s'] and a['q'] < b['q'] - 1e-6 and a['q'] + a['d'] > b['q'] + 1e-6:
                a.setdefault('cut', []).append(b['q'])
    return [n for n in notes if n.get('cut')]


def page(notes, bars, tuning, meta):
    NS = len(tuning)
    notes = sorted(notes, key=lambda n: (round(n['q'], 6), -n['s']))
    shp = shapes(notes)
    # each note's hand position: the lowest fret of the shape it is in (1 for open strings before any shape)
    pos, si = [], -1
    for n in notes:
        while si + 1 < len(shp) and shp[si + 1]['q'] <= n['q'] + 1e-6:
            si += 1
        pos.append(shp[si]['lo'] if si >= 0 else 1)
    N = []
    for n, p in zip(notes, pos):
        z = {'q': round(n['q'], 6), 'd': round(n['d'], 6), 't': round(n['t'], 4), 'e': round(n['e'], 4), 's': n['s'], 'f': n['f'],
             'm': n['m'], 'r': n['r'], 'h': n.get('h'), 'p': p}
        if n.get('sl') is not None:
            z['sl'] = n['sl']
        N.append(z)
    data = {'notes': N, 'bars': bars, 'shapes': shp, 'open': {str(NS - i): m for i, m in enumerate(tuning)},
            'tempo': meta.get('tempo', 120), 'meter': meta['meter'], 'short': meta['title']}
    facts = ''.join('<li><span>%s</span><strong>%s</strong></li>' % (H.escape(a), H.escape(b)) for a, b in meta['facts'])
    t = open(os.path.join(HERE, 'template.html'), encoding='utf-8').read()
    js = json.dumps(data, ensure_ascii=False, separators=(',', ':')).replace('</', '<\\/')
    for k, v in (('{{TITLE}}', H.escape(meta['title'])), ('{{EYEBROW}}', H.escape(meta['eyebrow'])), ('{{H1}}', H.escape(meta['h1'])),
                 ('{{LEDE}}', H.escape(meta['lede'])), ('{{FACTS}}', facts), ('{{MORE}}', meta['more']),
                 ('{{STORE}}', meta['store']), ('{{DATA}}', js)):
        t = t.replace(k, v)
    assert '{{' not in t
    return t, data
