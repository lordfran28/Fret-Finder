#!/usr/bin/env python3
"""A Mutopia guitar score -> a Classical tab page (tools/tabpage), with every check on the way.

    python3 build.py SLUG [--out DIR]      builds DIR/SLUG/page.html and DIR/SLUG/report.json   (pieces.py has the list)

The notes are LilyPond's own reading of the edition (lydump.py, ffdump.ly), compared with LilyPond's MIDI of the
same score; the finished page's data is then read back and compared with that MIDI once more. A piece whose page
and MIDI differ by a single note, or that holds a grip tools/hand.py refuses, is not written.
"""
import argparse, glob, html as H, json, os, re, sys
from fractions import Fraction as F

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, '..')); sys.path.insert(0, os.path.join(HERE, '..', '..'))
import lydump, lyread, fingering, tabpage, hand
import pieces as P

NOTE = {'c': 'C', 'd': 'D', 'e': 'E', 'f': 'F', 'g': 'G', 'a': 'A', 'b': 'B'}
LICENSES = {'CC-BY-SA-4.0': 'Creative Commons Attribution-ShareAlike 4.0', 'CC-BY-4.0': 'Creative Commons Attribution 4.0',
            'CC0-1.0': 'Creative Commons CC0 1.0 (public domain)', 'Public Domain': 'public domain'}
LEAD = 0.6


def ordinal(n):
    return '%d%s' % (n, 'th' if 10 <= n % 100 <= 20 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th'))


def header(text, k):
    m = re.search(r'(?m)^\s*' + k + r'\s*=\s*"((?:[^"\\]|\\.)*)"', text)
    return m.group(1).strip() if m else ''


def key_name(text):
    m = re.search(r'\\key\s+([a-g])(is|es|s)?\s*\\(major|minor)', text)
    if not m: return ''
    return NOTE[m.group(1)] + {'is': '♯', 'es': '♭', 's': '♭', None: ''}[m.group(2)] + ' ' + m.group(3)


def ranges(nums):
    nums = sorted(set(nums)); out = []
    for n in nums:
        if out and n == out[-1][1] + 1: out[-1][1] = n
        else: out.append([n, n])
    bits = [str(a) if a == b else '%d–%d' % (a, b) for a, b in out]
    return bits[0] if len(bits) == 1 else ', '.join(bits[:-1]) + ' and ' + bits[-1]


def roles(ns):
    """t tune, i inner voice, b bass (the thumb): by the edition's voices where it has them, else by string."""
    voices = {}
    for n in ns: voices.setdefault(n['voice'], []).append(n['m'])
    if len(voices) >= 2:
        mean = {v: sum(m) / len(m) for v, m in voices.items()}
        order = sorted(mean, key=lambda v: mean[v])
        role = {order[0]: 'b', order[-1]: 't'}
        for v in order[1:-1]: role[v] = 'i'
        for v, m in voices.items():
            nm = next(n['vname'] for n in ns if n['voice'] == v).lower()
            if re.search(r'bass|lower|low|down|two$|ii$', nm) and mean[v] < 57: role[v] = 'b'
        for n in ns: n['r'] = role[n['voice']]
    else:
        qs = {}
        for n in ns: qs.setdefault(n['q'], []).append(n)
        for g in qs.values():
            g.sort(key=lambda n: n['m'])
            for k, n in enumerate(g):
                n['r'] = 'b' if (n['s'] >= 4 and k == 0) else ('t' if k == len(g) - 1 else 'i')


def build(slug, outdir, work):
    cfg = P.PIECES[slug]
    src = os.path.join(P.MUTOPIA, cfg['ly'])
    raw = open(src, encoding='utf-8', errors='replace').read()
    lic = header(raw, 'license') or header(raw, 'copyright')
    assert lic in LICENSES, ('licence not on the list', lic)
    mid_id = re.search(r'Mutopia-[0-9/]+-[0-9]+', raw).group(0)
    rep = {'slug': slug, 'title': cfg['title'], 'mutopia': mid_id, 'license': lic, 'ly': cfg['ly'], 'problems': []}
    bad = rep['problems']
    w = os.path.join(work, slug)
    rc, nscore, log = lydump.run(src, w, cfg.get('subs', ()))
    if rc != 0: bad.append('LilyPond stopped: ' + log[-300:])
    piece = lyread.load(w, cfg.get('score', 0))
    rep['layout_scores'] = piece['nscores']
    if piece['nscores'] != 1 and 'score' not in cfg: bad.append('%d scores in the file; say which' % piece['nscores'])
    ns = lyread.notes(piece, cfg.get('shift'))
    arts = sorted({a for _, a in piece['arts']})
    rep['articulations'] = arts
    fuss = [a for a in arts if re.search(r'trill|prall|mordent|turn|harm|x:', a)]
    if fuss and not cfg.get('ornaments_ok'): bad.append('ornaments the page would not play: ' + ', '.join(fuss))
    if any(n['harm'] for n in ns) and not cfg.get('ornaments_ok'): bad.append('harmonics')
    if any(n.get('tie_open') for n in ns): rep['open_ties'] = sum(1 for n in ns if n.get('tie_open'))
    # a repeat written in one voice and not in the others pulls the voices apart when it is played out (LilyPond's own
    # MIDI goes wrong with it): a voice that carries the piece must last as long as the piece
    ends = {}
    for n in piece['raw']: ends.setdefault(n['voice'], []).append(n['t'] + n['len'])
    last_ = max(max(v) for v in ends.values())
    rep['voice_ends'] = sorted(float(max(v) * 4) for v in ends.values())
    if any(max(v) < last_ * F(7, 8) and len(v) > len(piece['raw']) / 5 for v in ends.values()): bad.append('the voices end apart: %s' % rep['voice_ends'])
    # LilyPond's MIDI of the same score
    mids = sorted(glob.glob(os.path.join(w, '*.mid*')))
    if not mids: bad.append('no MIDI from LilyPond')
    midi = mids[cfg.get('midi', 0)] if mids else None
    tempo_us = None
    msh = 0
    if cfg.get('midi_late'): lyread.LATE[midi] = cfg['midi_late']
    if midi:
        lyread.snap_to([n for n in ns if not n['grace']], midi)
        msh = lyread.midi_octave(ns, midi); rep['midi_octave'] = msh
        lost = lyread.graces_from_midi(ns, midi, msh)
        if lost: bad.append('%d grace notes not found in the MIDI' % len(lost))
        diff, lens, tempo_us = lyread.midi_check(ns, midi, msh)
        rep['midi_notes'] = len(lyread.midi_notes(midi)[0])
        if diff: bad.append('%d notes differ from LilyPond\'s MIDI, first %s' % (len(diff), diff[:4]))
        if lens: bad.append('%d lengths differ from LilyPond\'s MIDI, first %s' % (len(lens), lens[:4]))
    rep['graces'] = sum(1 for n in ns if n['grace'])
    rep['grace_runs'] = lyread.settle_graces(ns)
    score_end = max(st['t'] for st in piece['steps']) * 4
    segs = None
    tuning = fingering.DROP_D if cfg.get('tuning') == 'dropD' else fingering.STD
    lo = min(n['m'] for n in ns)
    if lo < tuning[0]: bad.append('goes below the lowest string (%d)' % lo)
    end = max(n['q'] + n['d'] for n in ns)
    bars = [b for b in lyread.bars(piece, end) if b[0] < end]
    if cfg.get('close_gaps'):
        bars, rep['gaps_closed'] = lyread.close_gaps(ns, bars)
        end = max(n['q'] + n['d'] for n in ns)
    q0 = min(bars[0][0], min(n['q'] for n in ns))
    # slurs: consecutive notes of a voice under one slur
    spans = {}
    for (voice, t, g), d in piece['slurs']:
        spans.setdefault(voice, []).append(((t + g) * 4, d))
    index = {(n['q'], n['m']): n for n in ns}
    keyed = {}
    for n in ns:
        for k in [n['key']] + n.get('also_keys', []): keyed[((k[1] + k[2]) * 4, n['m'])] = n      # by its written moment, graces included
    def placed(q, m):
        return [keyed[(q, m)]] if (q, m) in keyed else []
    slur_pairs = []
    for voice, ev in spans.items():
        ev.sort(key=lambda e: (e[0], -e[1]))             # a stop before a start at the same moment
        vn = sorted([n for n in piece['raw'] if n['voice'] == voice], key=lambda n: n['t'] + n['g'])
        sh = cfg.get('shift')
        opens = []
        for q, d in ev:
            if d == -1: opens.append(q)
            elif d == 1 and opens:
                a = opens.pop(0)
                inside = [n for n in vn if a <= (n['t'] + n['g']) * 4 <= q]
                byq = {}
                for n in inside: byq.setdefault((n['t'] + n['g']) * 4, []).append(n)
                seq = [byq[k] for k in sorted(byq)]
                for x, y in zip(seq, seq[1:]):
                    if len(x) == 1 and len(y) == 1:
                        def fin(n):
                            s2 = sh if sh is not None else (0 if n['clef'] == -7 else -12)
                            return placed((n['t'] + n['g']) * 4, 60 + n['semi'] + s2)
                        for na, nb in zip(fin(x[0]), fin(y[0])):
                            if na is not nb and na['m'] != nb['m'] and na['q'] < nb['q']:
                                slur_pairs.append((na, nb))
    # slides: the note marked, to the next note of its voice (drawn as an arc and sounded by the left hand, like a slur)
    slides = 0
    for voice, t, g in piece['gliss']:
        vn = sorted({(n['t'], n['g']) for n in piece['raw'] if n['voice'] == voice})
        nx = next((x for x in vn if x > (t, g)), None)
        a = [n for n in ns if n['key'] == (voice, t, g)]
        b = [n for n in ns if nx and n['key'] == (voice,) + nx]
        if len(a) == 1 and len(b) == 1 and (a[0], b[0]) not in slur_pairs: slur_pairs.append((a[0], b[0])); slides += 1
    rep['slides'] = [len(piece['gliss']), slides]
    for a, b in slur_pairs: b['slur_from'] = a
    for n in ns:
        if n.get('string') and n.get('fing') == 0 and tuning[6 - n['string']] != n['m']:
            n['fing'] = None; n['mark_clash'] = True     # a 0 and a string number that can't both be true: the string stays
    for k, v in cfg.get('strings', {}).items():           # (beat, midi) -> string, decided by hand and said on the page
        index[(F(k[0]), k[1])]['string_pick'] = v
    try:
        fingering.solve(ns, tuning, slurs=True)
    except ValueError as e:
        bad.append(str(e)); return rep, None
    # the same bar, the same fingering: a bar that comes back note for note (a repeat written out, a reprise) takes
    # the strings and frets of its first time, unless that would cut a held note or make a grip no hand holds
    sig, first, same, differ = {}, {}, 0, []
    for bi, (bq, bl, _, _) in enumerate(bars):
        g = [n for n in ns if bq <= n['q'] < bq + bl]
        k = tuple(sorted((n['q'] - bq, n['m'], n['d']) for n in g))
        if not g: continue
        if k not in first: first[k] = (bi, g); continue
        src = {(n['q'] - bars[first[k][0]][0], n['m']): (n['s'], n['f']) for n in first[k][1]}
        if all(src[(n['q'] - bq, n['m'])] == (n['s'], n['f']) for n in g): same += 1; continue
        old_ = [(n['s'], n['f']) for n in g]
        before = fingering.review(ns, tuning)
        for n in g: n['s'], n['f'] = src[(n['q'] - bq, n['m'])]
        after = fingering.review(ns, tuning)
        if len(after['cut']) > len(before['cut']) or len(after['grip']) > len(before['grip']) or len(after['marks']) > len(before['marks']):
            for n, (s_, f_) in zip(g, old_): n['s'], n['f'] = s_, f_
            differ.append(bi + 1)
    rep['bars_that_return'] = dict(same=same, kept_different=differ)
    # repeats kept in a voice of their own (only bar lines and skips): \\unfoldRepeats lengthens that voice and leaves
    # the notes played once, and the score's clock runs on past the last note. Such a piece is written out here from
    # the sections pieces.py names (fingered once, so a section is the same each time it comes), and must then end
    # where LilyPond's own unfolded clock ends.
    read_end = max(n['q'] + n['d'] for n in ns)
    if cfg.get('unfold'):
        segs, at, out, pairs = [], F(0), [], []
        for a, b, times in cfg['unfold']:
            for _ in range(times):
                segs.append((at, at + F(b) - F(a), F(a))); at += F(b) - F(a)
        for pa, pb, sa in segs:
            copies = {}
            for n in ns:
                if sa <= n['q'] < sa + (pb - pa):
                    c = dict(n); c['q'] = n['q'] - sa + pa; c['mq'] = n['mq'] - sa + pa; c.pop('slur_from', None); copies[id(n)] = c; out.append(c)
            for x, y in slur_pairs:
                if id(x) in copies and id(y) in copies:
                    pairs.append((copies[id(x)], copies[id(y)])); copies[id(y)]['slur_from'] = copies[id(x)]
        ns = sorted(out, key=lambda n: (n['q'], n['m'])); slur_pairs = pairs
        end = max(n['q'] + n['d'] for n in ns)
        if cfg.get('once'):                              # the score was read once through: its bars are written out with the notes
            out = []
            for pa, pb, sa in segs:
                for a, l, printed_, up in bars:
                    lo_, hi_ = max(a, sa), min(a + l, sa + pb - pa)
                    if hi_ > lo_: out.append((lo_ - sa + pa, hi_ - lo_, printed_, up or lo_ > a or (lo_ == sa and pa > 0 and hi_ - lo_ < bars[1][1])))
            bars = [b for b in out if b[0] < end]
        else: bars = [b for b in lyread.bars(piece, end) if b[0] < end]
        rep['unfolded_here'] = [[float(a), float(b), t] for a, b, t in cfg['unfold']]
    if abs(score_end - (read_end if cfg.get('once') else max(n['q'] + n['d'] for n in ns))) > 8:
        bad.append('the notes end at beat %s and the score at beat %s: repeats in a voice of their own?' % (float(max(n['q'] + n['d'] for n in ns)), float(score_end)))
    lifted = fingering.lift(ns, tuning) if cfg.get('lifts_ok') else []
    rv = fingering.review(ns, tuning)
    rep['review'] = {k: len(v) for k, v in rv.items()}
    if rv['pitch']: bad.append('wrong pitch on the page')
    if rv['grip']: bad.append('grips no hand holds: %s' % rv['grip'][:5])
    rep['marks_unmet'] = [(k, float(n['q']), n['m']) for k, n in rv['marks']]
    for k, n in rv['marks']: n['mark_unmet'] = k
    roles(ns)
    # time
    bpm = cfg.get('bpm') or (60e6 / tempo_us if tempo_us else 90)
    spq = 60.0 / bpm
    tm = lambda q: LEAD + float(q - q0) * spq
    barlist, num = [], 0
    bar_of = []
    for i, (bq, bl, printed, pickup) in enumerate(bars):
        short_first = i == 0 and (pickup or (len(bars) > 1 and bl < bars[1][1]))
        if short_first or pickup: label = 0             # an upbeat, at the start or after a repeat, has no number of its own
        else: num += 1; label = num
        barlist.append([label, float(bq - q0), float(bl), round(tm(bq), 4)])
        bar_of.append((bq, bq + bl, label, printed))
    barlist.append([None, float(end - q0), 0, round(tm(end), 4)])
    def bar_at(q):
        for a, b, label, printed in bar_of:
            if a <= q < b: return label
        return bar_of[-1][2]
    # the page's notes
    notes = []
    for n in ns:
        z = dict(q=float(n['q'] - q0), d=float(n['d']), t=tm(n['q']), e=tm(n['q'] + n['d']), s=n['s'], f=n['f'], m=n['m'], r=n['r'],
                 h=(n['fing'] if n.get('fing') and n['f'] > 0 else None))
        n['z'] = z; notes.append(z)
    notes.sort(key=lambda z: (round(z['q'], 6), -z['s']))
    pos = {id(z): i for i, z in enumerate(notes)}
    nsl = 0
    for a, b in slur_pairs:
        if a['s'] == b['s'] and a['q'] < b['q']:
            a['z']['sl'] = pos[id(b['z'])]; nsl += 1
    rep['slurs'] = [len(slur_pairs), nsl]
    cuts = tabpage.check(notes, tuning)
    for z in notes: z.pop('cut', None)
    cut_bars = sorted({bar_at(p['q']) for p, n in rv['cut']})
    rep['cuts'] = len(rv['cut']); rep['cut_bars'] = cut_bars
    if len(rv['cut']) > cfg.get('cuts_ok', 0): bad.append('%d held notes cut by their own string (bars %s)' % (len(rv['cut']), ranges(cut_bars)))
    # facts
    meter = [int(x) for x in piece['steps'][0]['ts'].split('/')]
    meters = []
    for st in piece['steps']:
        if st['ts'] not in meters: meters.append(st['ts'])
    hi = max(n['f'] for n in ns)
    hib = sorted({bar_at(n['q']) for n in ns if n['f'] == hi})
    hib = [b for b in hib if b] or [1]                     # an upbeat has no number to name
    printed = len({b[2] for b in bars})
    key = cfg.get('key') or key_name(raw)
    if not key: bad.append('no key in the score: name it in pieces.py')
    unit = cfg.get('unit', '♩')
    per = cfg.get('unit_q', 1.0)
    tempo_word = cfg.get('tempo_word') or (re.search(r'\\tempo\s+"([^"]+)"', raw).group(1).strip(' .') if re.search(r'\\tempo\s+"([^"]+)"', raw) else '')
    tempo_txt = ('%s, about %s = %d' % (tempo_word, unit, round(bpm / per))) if tempo_word else 'about %s = %d' % (unit, round(bpm / per))
    nb = len([b for b in barlist[:-1] if b[0]])
    facts = [('Key', key), ('Tuning', 'Low E string to D' if cfg.get('tuning') == 'dropD' else 'standard'),
             ('Length', '%d bars, %s' % (nb, ', then '.join(meters))), ('Tempo', tempo_txt),
             ('Highest fret', ('%s (bar%s %s)' % (ordinal(hi), '' if len(hib) == 1 else 's', ranges(hib))) if len(hib) <= 8 else '%s (first in bar %d)' % (ordinal(hi), hib[0]))]
    # the bottom of the page
    marked_f = sum(1 for n in ns if n.get('fing') and n['f'] > 0); marked_s = sum(1 for n in ns if n.get('string') == n['s'])
    marked_o = sum(1 for n in ns if n.get('fing') == 0 and n['f'] == 0)
    rel = []
    rep_txt = ''
    if re.search(r'\\repeat\s+volta', raw) and not any('The repeat' in x for x in cfg.get('relates', [])):
        rep_txt = ' The repeats are written out, so you play straight down the page.'
    rel.append('<li><strong>Every note is kept.</strong> All %d notes of the edition are on the page, at their pitch and in their time.%s</li>' % (len(ns), rep_txt))
    if marked_f or marked_s or marked_o:
        bits = []
        if marked_s: bits.append('its string numbers put %d note%s on the string it asks for' % (marked_s, '' if marked_s == 1 else 's'))
        if marked_o: bits.append('its open strings are open')
        if marked_f: bits.append('its left-hand fingers (%d of them) stand beside the frets' % marked_f)
        rel.append('<li><strong>The edition’s own marks.</strong> %s. Everywhere else the string was chosen for the hand: one position at a time, the held notes kept under their fingers.</li>' % (bits[0][0].upper() + '; '.join(bits)[1:]))
    else:
        rel.append('<li><strong>Strings and frets.</strong> The edition marks no strings or fingers, so each note is placed for the hand: one position at a time, the held notes kept under their fingers, open strings where the piece was written for them.</li>')
    unmet = sorted({bar_at(n['q']) for n in ns if n.get('mark_unmet')})
    rep['marks_unmet_bars'] = unmet
    if unmet != sorted(cfg.get('marks_ok', [])): bad.append('edition marks not followed in bars %s (looked at and explained: %s)' % (unmet, cfg.get('marks_ok', [])))
    clash = sorted({bar_at(n['q']) for n in ns if n.get('mark_clash')})
    if clash:
        rel.append('<li><strong>Bar%s %s.</strong> The edition gives an open-string 0 and a string number on the same note, and they can’t both be true; the page follows the string number.</li>' % ('' if len(clash) == 1 else 's', ranges(clash)))
    picks = sorted({bar_at(n['q']) for n in ns if n.get('string_pick')})
    if cut_bars:
        rel.append('<li><strong>A note that can’t ring on.</strong> In bar%s %s a held note has to give its string to the next note before its written length is up; the edition leaves no other way.</li>' % ('' if len(cut_bars) == 1 else 's', ranges(cut_bars)))
    if lifted:
        lb = sorted({bar_at(q) for n, q in lifted}); rep['lifts'] = len(lifted); rep['lift_bars'] = lb
        if len(lifted) > cfg['lifts_ok']: bad.append('%d held notes let go (bars %s)' % (len(lifted), ranges(lb)))
        rel.append('<li><strong>Let go early.</strong> In bar%s %s a note is written to last while the hand has to reach somewhere else. The page lets it go at that moment, as a player does.</li>' % ('' if len(lb) == 1 else 's', ranges(lb)))
    # a finger printed on a note the page plays open (the only place the hand can have it there), or a 0 no string gives
    names = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'G♯', 'A', 'B♭', 'B']
    st = [n for n in ns if n.get('mark_unmet') == 'stopped']
    if st:
        sb = sorted({bar_at(n['q']) for n in st})
        rel.append('<li><strong>Fingers on open strings.</strong> In bar%s %s the edition prints a finger number on a note that is an open string under the hand; the page plays it open.</li>' % ('' if len(sb) == 1 else 's', ranges(sb)))
    for n in ns:
        if n.get('mark_unmet') == 'open': rel.append('<li><strong>Bar %d.</strong> The edition prints a 0 on the %s, which no open string gives; the page plays it at the %s fret.</li>' % (bar_at(n['q']), names[n['m'] % 12], ordinal(n['f'])))
    orn = {}
    for t, a in piece['arts']:
        if a in ('trill', 'mordent', 'prall', 'turn', 'trillspan'):
            q = next((n['q'] for n in ns if n['key'][1] == t and not n['grace']), None)
            if q is not None: orn.setdefault({'trillspan': 'trill', 'prall': 'short trill'}.get(a, a), set()).add(bar_at(q))
    if orn and not cfg.get('unfold'):
        rel.append('<li><strong>Ornaments.</strong> The edition marks %s. The page plays the plain note there; add them once the notes are easy.</li>' % '; '.join('a %s in bar%s %s' % (k, '' if len(v) == 1 else 's', ranges(v)) for k, v in sorted(orn.items())))
    if rep['slides'][1]: rel.append('<li><strong>Slides.</strong> An arc between two numbers on one string that are marked to slide is played with the same finger, without letting go of the string.</li>')
    for extra in cfg.get('relates', []): rel.append('<li>%s</li>' % extra)
    hows = list(cfg['how'])
    opens = sum(1 for n in ns if n['f'] == 0)
    if hi <= 4:
        hows.append(('The hand', 'It stays at the bottom of the neck from start to finish: nothing is higher than the %s fret, and %d of the %d notes are open strings.' % (ordinal(hi), opens, len(ns))))
    else:
        lowbars = sum(1 for a_, b_, lab, pr in bar_of if max([n['f'] for n in ns if a_ <= n['q'] < b_] or [0]) <= 4)
        where_hi = ('in bar%s %s' % ('' if len(hib) == 1 else 's', ranges(hib))) if len(hib) <= 8 else 'first in bar %d' % hib[0]
        hows.append(('The hand', '%d of the %d bars lie within the first four frets. The highest note is at the %s fret, %s; a diagram stands wherever the hand takes a new place.'
                     % (lowbars, len(bar_of), ordinal(hi), where_hi)))
    how = ''.join('<li><strong>%s</strong> %s</li>' % (H.escape(a), H.escape(b)) for a, b in hows)
    credit = cfg.get('credit')
    if not credit:
        mt = header(raw, 'maintainer'); so = header(raw, 'source')
        credit = 'typeset by %s' % mt + ((' from the print of %s' % so.rstrip('.')) if so and not re.search(r'not known|http|unknown', so, re.I) else '')
    rep['credit'] = credit
    foot = ('The notes come from the Mutopia Project’s edition of the piece (%s), %s, shared under the %s licence; this page is shared the same way. '
            'The sound is a real guitar, recorded note by note, played at %s.' % (mid_id, credit, LICENSES[lic], tempo_txt.split(', ')[-1]))
    more = ('    <h2>How to play it</h2>\n    <ul>%s</ul>\n    <h2>How this page relates to the score</h2>\n    <ul>%s</ul>\n    <p class="foot">%s</p>'
            % (how, ''.join(rel), H.escape(foot)))
    comp = cfg['title'].split(' – ')[0]
    meta = dict(title=cfg['title'], eyebrow='%s · %s · guitar%s' % (comp, cfg['eyebrow'], ', drop D' if cfg.get('tuning') == 'dropD' else ''),
                h1=cfg['h1'], lede=cfg['lede'], facts=facts, more=more, store='fft-' + slug + '-6', tempo=round(bpm), meter=meter)
    page, data = tabpage.page(notes, barlist, tuning, meta)
    # the finished page, read back and held against LilyPond's MIDI once more
    back = json.loads(re.search(r'<script id="tab-data" type="application/json">(.*?)</script>', page, re.S).group(1).replace('<\\/', '</'))
    if midi:
        mid, _ = lyread.midi_notes(midi)
        sh = msh
        want = {}
        for q, d, m in mid: want[(float(q), m + sh)] = max(want.get((float(q), m + sh), 0), float(d))
        off = float(-min(n['q'] for n in ns)) if min(n['q'] for n in ns) < 0 else 0.0
        base = float(q0)
        # the page's note -> the same note's place and written length in the score (they differ only around a grace note)
        true = {(round(float(n['q']), 5), n['m']): (float(n['mq']), float(n['wd']), float(n['d'])) for n in ns}
        got = {}
        for z in back['notes']:
            tq, td, pd = true.get((round(z['q'] + base, 5), z['m']), (z['q'] + base, z['d'], z['d']))
            got[(round(tq + off, 5), z['m'])] = td if abs(pd - z['d']) < 1e-5 else z['d']
        if segs:
            # fold the page back onto the score as written: every section must come out the same each time it is played
            folded, times = {}, {}
            for (q, m), d in got.items():
                pa, pb, sa = next(sg for sg in segs if float(sg[0]) - 1e-6 <= q < float(sg[1]) - 1e-6)
                k = (round(q - float(pa) + float(sa), 5), m)
                if k in folded and abs(folded[k] - d) > 1e-6: bad.append('a repeated section differs from its first time at beat %s' % q)
                folded[k] = d; times[k] = times.get(k, 0) + 1
            need = {}
            for a, b, t in cfg['unfold']:
                for k in want:
                    if float(a) - 1e-6 <= k[0] < float(b) - 1e-6: need[(round(k[0], 5), k[1])] = need.get((round(k[0], 5), k[1]), 0) + t
            if times != need: bad.append('the written-out repeats do not hold every note the right number of times')
            got = folded
        want = {(round(k[0], 5), k[1]): v for k, v in want.items()}
        miss = sorted(set(want) - set(got)); extra = sorted(set(got) - set(want))
        # a pitch struck again while still written to sound ends early in a MIDI file (see lyread.midi_check)
        again = {}
        for (q, m) in got: again.setdefault(m, []).append(q)
        gr_at = [float(n['mq']) + off for n in ns if n['grace']]
        def same(k):
            if abs(want[k] - got[k]) < 1e-5: return True
            if want[k] < got[k] and any(abs(k[0] + want[k] - g_) < 0.01 for g_ in gr_at): return True
            later = sorted(q for q in again[k[1]] if k[0] < q < k[0] + got[k] - 1e-6)
            return bool(later) and (abs(want[k] - (later[0] - k[0])) < 1e-5 or want[k] >= got[k])
        wrong = [k for k in want if k in got and not same(k)]
        tun = {int(s): m for s, m in back['open'].items()}
        offp = [z for z in back['notes'] if tun[z['s']] + z['f'] != z['m']]
        rep['page_vs_midi'] = dict(page=len(got), midi=len(want), missing=len(miss), extra=len(extra), lengths=len(wrong), off_pitch=len(offp))
        if miss or extra or wrong or offp: bad.append('the finished page and the MIDI differ: %s' % rep['page_vs_midi'])
    rep.update(notes=len(ns), bars=nb, printed_bars=printed, meter=meter, bpm=round(bpm, 1), key=key, shapes=len(data['shapes']),
               marks=dict(fingers=marked_f, strings=marked_s, opens=marked_o, clash=clash), highest=[hi, hib],
               bar_lengths=sorted({b[2] for b in barlist[:-1]}), seconds=round(tm(end), 1))
    odd = [b[0] for b in barlist[1:-2] if abs(b[2] - barlist[1][2]) > 1e-9]
    rep['odd_bars'] = odd
    if bad: return rep, None
    os.makedirs(os.path.join(outdir, slug), exist_ok=True)
    open(os.path.join(outdir, slug, 'page.html'), 'w', encoding='utf-8').write(page)
    return rep, page


if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('slug', nargs='+'); ap.add_argument('--out', default='/home/claude/mutopia/out'); ap.add_argument('--work', default='/home/claude/mutopia/work')
    a = ap.parse_args()
    for slug in a.slug:
        rep, page = build(slug, a.out, a.work)
        os.makedirs(os.path.join(a.out, slug), exist_ok=True)
        json.dump(rep, open(os.path.join(a.out, slug, 'report.json'), 'w'), indent=1, ensure_ascii=False, default=str)
        print(json.dumps(rep, ensure_ascii=False, default=str))
        print('==', slug, 'WRITTEN' if page else 'NOT WRITTEN')
