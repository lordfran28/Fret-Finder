"""Find the places on the shelf that want a minor sixth, a tritone sub or an augmented sixth.

His rule, 7 December 2026: the arrangements are short of the chords that build tension and
then resolve - the minor sixth and its relatives. This looks for the spots where one of
those fits the harmony that is already there, so nothing has to be invented.

What it looks for, per song, after working out the key from the chords actually used:

  minor iv   IV (or IVmaj7) moving to I            -> put iv6 between them
  ger6       ii-V-I, or any V-I                    -> put bII7 in front of the V
  tritone    V-I                                   -> replace V with bII7
  cliche     a minor chord held for two bars       -> m, m(maj7), m7, m6 walking down

Reports, never edits. Applying is a separate pass so the choices can be read first.
"""
import os, re, json, glob, collections

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PC = ['C', 'C#', 'D', 'D#', 'E', 'F', 'F#', 'G', 'G#', 'A', 'A#', 'B']
IDX = {}
for i, n in enumerate(PC):
    IDX[n] = i
for n, i in list(IDX.items()):
    pass
for flat, i in (('Db', 1), ('Eb', 3), ('Gb', 6), ('Ab', 8), ('Bb', 10),
                ('Cb', 11), ('Fb', 4), ('E#', 5), ('B#', 0)):
    IDX[flat] = i

ROOTRE = re.compile(r'^([A-G](?:#|b|♯|♭)?)(.*)$')
MAJ = {0, 2, 4, 5, 7, 9, 11}


def parse(sym):
    """-> (root pc, quality string, bass pc or None). None if it isn't a chord."""
    if not sym or sym in ('N.C.', 'NC'):
        return None
    s = sym.replace('♯', '#').replace('♭', 'b')
    bass = None
    if '/' in s:
        s, b = s.split('/', 1)
        m = ROOTRE.match(b)
        if m and m.group(1) in IDX:
            bass = IDX[m.group(1)]
    m = ROOTRE.match(s)
    if not m or m.group(1) not in IDX:
        return None
    return IDX[m.group(1)], m.group(2), bass


def quality(q):
    q = q.lower()
    if q.startswith('m') and not q.startswith('maj'):
        return 'min'
    if 'dim' in q or 'o7' in q:
        return 'dim'
    if 'aug' in q or '+' in q:
        return 'aug'
    if q.startswith('7') or q.startswith('9') or q.startswith('13') or q.startswith('11'):
        return 'dom'
    return 'maj'


def key_of(chords):
    """Pick the major key whose scale explains the most chord roots."""
    roots = [c[0] for c in chords if c]
    best, score = 0, -1
    for k in range(12):
        s = sum(1 for r in roots if (r - k) % 12 in MAJ)
        # a tonic that actually appears, and a dominant, both help
        s += 2 * sum(1 for c in chords if c and c[0] == k and quality(c[1]) == 'maj')
        s += 2 * sum(1 for c in chords if c and (c[0] - k) % 12 == 7 and quality(c[1]) == 'dom')
        if s > score:
            score, best = s, k
    return best, score


def data_of(path):
    h = open(path, encoding='utf-8').read()
    i = h.find('const DATA = ')
    if i < 0:
        return None
    return json.JSONDecoder().raw_decode(h[i + 13:])[0]


def bars_of(D):
    out = []
    for t in (D.get('tracks') or []):
        for b in (t.get('bars') or []):
            names = [it[1] for it in (b.get('items') or [])
                     if isinstance(it, list) and it and it[0] in ('C', 'K')]
            out.append((b.get('label'), b.get('sec') or '', names))
        break
    return out


def find(path):
    D = data_of(path)
    if not D:
        return None
    bars = bars_of(D)
    flat = []                                  # (bar index, label, section, chord sym)
    for i, (lab, sec, names) in enumerate(bars):
        for n in names:
            flat.append((i, lab, sec, n))
    parsed = [parse(n) for _, _, _, n in flat]
    if sum(1 for p in parsed if p) < 6:
        return None
    key, _ = key_of(parsed)

    hits = []
    for j in range(len(flat) - 1):
        a, b = parsed[j], parsed[j + 1]
        if not a or not b:
            continue
        ra, qa = a[0], quality(a[1])
        rb, qb = b[0], quality(b[1])
        da, db = (ra - key) % 12, (rb - key) % 12

        # IV -> I : the minor fourth belongs between them
        if da == 5 and qa == 'maj' and db == 0 and qb in ('maj',):
            hits.append(('minor iv', j, '%s -> %sm6 -> %s'
                         % (flat[j][3], PC[ra], flat[j + 1][3])))
        # V -> I : an augmented sixth / tritone sub in front of the V
        if da == 7 and qa == 'dom' and db == 0:
            hits.append(('ger6 before V', j, '%s%s -> %s -> %s'
                         % (PC[(ra + 1) % 12], '7', flat[j][3], flat[j + 1][3])))
        # a minor chord sitting still across a bar line: the line walks down
        if qa == 'min' and qb == 'min' and ra == rb and flat[j][0] != flat[j + 1][0]:
            hits.append(('line cliche', j, '%sm -> %sm(maj7) -> %sm7 -> %sm6'
                         % (PC[ra], PC[ra], PC[ra], PC[ra])))

    # what the song already has, so we do not report what is done
    have6 = sorted({n for _, _, _, n in flat if re.search(r'm6\b|m6$', n)})
    return dict(song=os.path.basename(os.path.dirname(path)), file=os.path.basename(path),
                key=PC[key] + ' major', bars=len(bars), chords=len(flat),
                already_m6=have6, hits=hits)


if __name__ == '__main__':
    rows = []
    for p in sorted(glob.glob(os.path.join(ROOT, 'songs', '*', 'index.html'))):
        r = find(p)
        if r:
            rows.append(r)
    rows.sort(key=lambda r: -len(r['hits']))
    print('%-34s %-9s %5s %5s  %s' % ('song', 'key', 'bars', 'hits', 'already has m6'))
    for r in rows:
        print('%-34s %-9s %5d %5d  %s'
              % (r['song'][:34], r['key'], r['bars'], len(r['hits']),
                 ' '.join(r['already_m6'][:4]) or '-'))
    print()
    tot = collections.Counter(h[0] for r in rows for h in r['hits'])
    print('opportunities by kind:', dict(tot))
    print('songs with none:', sum(1 for r in rows if not r['hits']))
    json.dump(rows, open('/tmp/primal.json', 'w'), indent=1)
