"""A chord name as the pages write it -> the notes it asks for.

Covers what is actually on the shelf: plain triads, 6, 7, maj7, 9, 11, 13, m7, m9,
m11, m6, m(maj7), m(add9), add9, 6/9, dim7, m7b5, sus2, sus4, 7sus4, 9sus4, 13sus4,
the altered dominants (7b5, 7#5, 7b9, 7#9, 7#11, 7b13, 9#11), aug, 5, and any of
them over a slash bass.

   read(name) -> {root, bass, all, need, label} or None
     all  - every note the chord names
     need - the ones that must be there for it to be that chord
"""
import re

PCN = {'C': 0, 'C#': 1, 'Db': 1, 'D': 2, 'D#': 3, 'Eb': 3, 'E': 4, 'E#': 5,
       'Fb': 4, 'F': 5, 'F#': 6, 'Gb': 6, 'G': 7, 'G#': 8, 'Ab': 8, 'A': 9,
       'A#': 10, 'Bb': 10, 'B': 11, 'B#': 0, 'Cb': 11}
NAMES = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'G♭', 'G', 'A♭', 'A', 'B♭', 'B']


def plain(n):
    return (str(n).replace('♭', 'b').replace('♯', '#')
            .replace('°7', 'dim7').replace('°', 'dim')
            .replace('ø7', 'm7b5').replace('ø', 'm7b5')
            .replace('Δ', 'maj7').replace('(', '').replace(')', ''))


def read(name):
    s = plain(name).strip()
    if not s or s == 'rest' or re.search(r'\s', s):
        return None                                  # blank, a rest, or two chords in one field
    bass = None
    m = re.search(r'/([A-G](?:#|b)?)$', s)
    if m:
        bass = PCN[m.group(1)]
        s = s[:m.start()]
    m = re.match(r'^([A-G](?:#|b)?)', s)
    if not m:
        return None
    root = PCN[m.group(1)]
    q = s[m.end():]

    third, fifth = 4, 7
    core = set()                                     # what makes it this chord
    extra = set()                                    # colour it names but can be left out

    if q.startswith('dim7'):
        third, fifth, q = 3, 6, q[4:]
        core = {9}
    elif q.startswith('dim'):
        third, fifth, q = 3, 6, q[3:]
    elif q.startswith('m7b5'):
        third, fifth, q = 3, 6, q[4:]
        core = {10}
    elif q.startswith('aug') or q.startswith('+'):
        fifth, q = 8, q[3:] if q.startswith('aug') else q[1:]
    elif q.startswith('maj'):
        pass                                         # maj7, maj9 ... handled below
    elif q.startswith('m'):
        third, q = 3, q[1:]

    # a suspension replaces the third wherever it is written: sus4, 7sus4, 13sus4
    sus = None
    for tag, iv in (('sus4', 5), ('sus2', 2), ('sus', 5)):
        if tag in q:
            sus = iv
            q = q.replace(tag, '', 1)
            break

    if q == '5':
        return dict(root=root, bass=bass if bass is not None else root,
                    all={root % 12, (root + 7) % 12},
                    need={root % 12, (root + 7) % 12}, label=str(name))

    # the sevenths and the numbers above them
    if re.match(r'^maj(7|9|11|13)?', q):
        n = re.match(r'^maj(7|9|11|13)?', q)
        core.add(11)
        deg = n.group(1) or '7'
        if deg in ('9', '11', '13'):
            extra.add(2)
        if deg in ('11', '13'):
            extra.add(5)
        if deg == '13':
            extra.add(9)
        q = q[n.end():]
    elif re.match(r'^(13|11|9|7|6)', q):
        n = re.match(r'^(13|11|9|7|6)', q)
        d = n.group(1)
        if d == '6':
            core.add(9)
        else:
            core.add(10)
            if d in ('9', '11', '13'):
                core.add(2)
            if d in ('11',):
                core.add(5)
            if d == '13':
                core.add(9)
                extra.add(2)
        q = q[n.end():]

    if q.startswith('/9'):                           # 6/9
        core.add(2); q = q[2:]
    if q.startswith('9') and 9 in core:              # 69
        core.add(2); q = q[1:]

    for tag, iv, drop in (('b5', 6, 7), ('#5', 8, 7), ('#11', 6, None), ('b9', 1, None),
                          ('#9', 3, None), ('b13', 8, None), ('11', 5, None),
                          ('9', 2, None), ('13', 9, None), ('add9', 2, None),
                          ('6', 9, None)):
        while tag in q:
            core.add(iv)
            if drop is not None and drop == fifth:
                fifth = iv
            q = q.replace(tag, '', 1)

    if sus is not None:
        third = sus
    allv = {0, third, fifth} | core | extra
    if bass is not None:
        allv.add((bass - root) % 12)                 # a chord over a bass of its own or not
    need = {0, third} | {x for x in core if x not in (2, 5, 9) or 9 in core}
    if fifth in (6, 8):
        need.add(fifth)
    if third in (2, 5):
        need = {0, third} | {x for x in core if x in (10, 11)}
    if bass is not None:
        need.discard(0)                              # over a slash bass the root may be left out
        need.add((bass - root) % 12)
    return dict(root=root, bass=bass if bass is not None else root,
                all={(root + i) % 12 for i in allv},
                need={(root + i) % 12 for i in need},
                label=str(name))
