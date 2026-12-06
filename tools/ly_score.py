"""Read a LilyPond score into plain notes, so a page can be built from the printed
edition and not from memory.

    import ly_score
    score = ly_score.read(path)      # Score: .parts {name: [Note]}, .meter, .key, .title

A Note carries (bar, where-in-the-bar, [midi...], length, tie, fingers); `where` and
`length` are in quarter notes and bar numbers start at 1. The reader carries LilyPond's
implied duration, relative pitch, chords in angle brackets, dotted notes, ties, tuplets,
multi-measure rests, pickups, and writes out repeats and their alternative endings in
playing order. Articulations, dynamics, slurs, beams and text are left out; left-hand
fingerings are kept, because on a guitar they say a great deal about where the hand is.

Written for the Mutopia library's guitar scores (Sor, Giuliani, Carcassi, Carulli,
Aguado, Tarrega, Coste, Mertz) and the Bach lute and cello suites in the same library.
Nothing here guesses: a bar that does not add up to its time signature is reported by
`check()`, not quietly patched.
"""
import os
import re
from fractions import Fraction as F

WHITE = [0, 2, 4, 5, 7, 9, 11]          # c d e f g a b
LETTERS = 'cdefgab'


class Note:
    __slots__ = ('bar', 'at', 'midi', 'len', 'tie', 'fing', 'rest')

    def __init__(self, bar, at, midi, ln, tie=False, fing=(), rest=False):
        self.bar, self.at, self.midi, self.len = bar, at, midi, ln
        self.tie, self.fing, self.rest = tie, tuple(fing), rest

    def __repr__(self):
        return '<%s %d@%s %s %s%s>' % ('rest' if self.rest else 'note', self.bar,
                                       self.at, self.midi, self.len, '~' if self.tie else '')


class Score:
    def __init__(self, parts, meter, key, title, composer, source):
        self.parts, self.meter, self.key = parts, meter, key
        self.title, self.composer, self.source = title, composer, source

    def bars(self):
        return max((n.bar for p in self.parts.values() for n in p), default=0)


# ---------------------------------------------------------------- the source text

def _drop_blocks(text, word):
    out, i = [], 0
    pat = re.compile(r'\\' + word + r'\s*\{')
    while True:
        m = pat.search(text, i)
        if not m:
            out.append(text[i:]); break
        out.append(text[i:m.start()])
        depth, k = 0, m.end() - 1
        while k < len(text):
            if text[k] == '{':
                depth += 1
            elif text[k] == '}':
                depth -= 1
                if depth == 0:
                    break
            k += 1
        i = k + 1
    return ''.join(out)


def clean(text):
    text = re.sub(r'%\{.*?%\}', ' ', text, flags=re.S)
    text = re.sub(r'%[^\n]*', ' ', text)
    for w in ('header', 'paper', 'layout', 'midi'):
        text = _drop_blocks(text, w)
    text = re.sub(r'#\([^\n]*\)', ' ', text)
    return text


def _meta(raw):
    def g(k):
        m = re.search(k + r'\s*=\s*"([^"]*)"', raw)
        return m.group(1) if m else ''
    return g('title'), g('composer'), g('source')


def gather(path):
    """The file and every sibling it includes, as one text."""
    raw = open(path, encoding='utf-8', errors='replace').read()
    here = os.path.dirname(os.path.abspath(path))
    text, seen = raw, set()
    stack = [(path, raw)]
    while stack:
        p, t = stack.pop()
        for m in re.finditer(r'\\include\s+"([^"]+)"', t):
            name = m.group(1)
            if name.endswith(('deutsch.ly', 'english.ly', 'nederlands.ly', 'italiano.ly',
                              'suomi.ly', 'svenska.ly', 'espanol.ly')):
                continue
            q = os.path.normpath(os.path.join(os.path.dirname(os.path.abspath(p)), name))
            if os.path.exists(q) and q not in seen:
                seen.add(q)
                s = open(q, encoding='utf-8', errors='replace').read()
                text += '\n' + s
                stack.append((q, s))
    return raw, text, here


def variables(text):
    """`name = \\relative c' { ... }` or `name = { ... }`, braces balanced."""
    out = {}
    for m in re.finditer(r'(?m)^\s*([A-Za-z][A-Za-z0-9]*)\s*=\s*', text):
        name, k = m.group(1), m.end()
        b = re.compile(r'\{|<<').search(text, k)
        if not b or b.start() - k > 60 or '=' in text[k:b.start()]:
            continue
        i, depth = b.start(), 0
        while i < len(text):
            if text.startswith('<<', i):
                depth += 1; i += 2; continue
            if text.startswith('>>', i):
                depth -= 1; i += 2
                if depth == 0:
                    break
                continue
            c = text[i]
            if c == '{':
                depth += 1
            elif c == '}':
                depth -= 1
                if depth == 0:
                    i += 1; break
            i += 1
        out[name] = text[k:i]
    return out


# ---------------------------------------------------------------- tokens

TOKEN = re.compile(r"""
    (?P<open><<|\{)
  | (?P<close>>>|\})
  | (?P<voicesep>\\\\)
  | (?P<cmd>\\[A-Za-z]+)
  | (?P<chord><[^<>]*>)
  | (?P<rest>\b[Rrs](?![a-zA-Z0-9]*[a-z]))
  | (?P<word>\b[a-h](?:is|es|s|f)*[',]*(?![a-zA-Z]))
  | (?P<ident>[A-Za-z][A-Za-z0-9]*)
  | (?P<num>\d+)
  | (?P<frac>/)
  | (?P<dot>\.)
  | (?P<tie>~)
  | (?P<bar>\|)
  | (?P<str>"[^"]*")
  | (?P<scm>\#[^\s]*)
  | (?P<other>\S)
""", re.X)

ARG_CMDS = {'tempo', 'mark', 'clef', 'key', 'time', 'partial', 'bar', 'tweak',
            'set', 'unset', 'override', 'revert', 'once', 'change', 'tuplet',
            'times', 'repeat', 'alternative', 'relative', 'transpose', 'new',
            'context', 'grace', 'acciaccatura', 'appoggiatura', 'afterGrace'}


def _scheme(body):
    """Take out the Scheme a score carries for engraving: #'(0 . 3), #(ly:make-moment 1 16),
    ##t, #'down. Left in, its dots and numbers read as durations."""
    out, i, n = [], 0, len(body)
    while i < n:
        if body[i] == '#':
            j = i + 1
            while j < n and body[j] in "'`,@":
                j += 1
            if j < n and body[j] == '(':
                depth, k = 0, j
                while k < n:
                    if body[k] == '(':
                        depth += 1
                    elif body[k] == ')':
                        depth -= 1
                        if depth == 0:
                            k += 1; break
                    k += 1
                out.append(' '); i = k; continue
            if j < n and body[j] == '"':
                k = body.find('"', j + 1)
                out.append(' '); i = (k + 1) if k > 0 else n; continue
            k = j
            while k < n and (body[k].isalnum() or body[k] in '.-_#:'):
                k += 1
            if k > i + 1:
                out.append(' '); i = k; continue
        out.append(body[i]); i += 1
    return ''.join(out)


def _tok(body):
    body = _scheme(body)
    # a hairpin or a slur written with a backslash would otherwise leave a stray
    # angle bracket behind and swallow the next notes as a chord
    body = re.sub(r'\\[<>!()\[\]~^_.|]', ' ', body)
    body = re.sub(r'\\(mf|mp|ppp|pp|p|fff|ff|f|sfz|sf|fp|cresc|dim|decresc)\b', ' ', body)
    return [(m.lastgroup, m.group()) for m in TOKEN.finditer(body)]


def _pitch_parts(tok, deutsch):
    m = re.match(r"([a-h])((?:is|es|s|f)*)([',]*)$", tok)
    if not m:
        return None
    letter, acc, marks = m.groups()
    alt = acc.count('is') - acc.count('es')
    if deutsch:
        if letter == 'h':
            letter, alt2 = 'b', 0
        elif letter == 'b':
            letter, alt2 = 'b', -1          # deutsch: b is B flat
        else:
            alt2 = 0
        alt += alt2
    elif letter == 'h':
        return None
    return LETTERS.index(letter), alt, marks.count("'") - marks.count(',')


def _midi(octave, step, alt):
    return 12 * (octave + 1) + WHITE[step] + alt


# ---------------------------------------------------------------- the walk

class Walker:
    def __init__(self, deutsch=False):
        self.deutsch = deutsch
        self.ref = None              # (octave, step) for \relative
        self.dur = F(1, 4)
        self.out = []
        self.t = F(0)                # quarter notes since the start
        self.tie = False
        self.times = []              # (when, n, d) every \time in playing order
        self.pickup = []             # (when, length) every \partial

    def abs_pitch(self, tok):
        p = _pitch_parts(tok, self.deutsch)
        if p is None:
            return None
        step, alt, marks = p
        if self.ref is None:
            octave = getattr(self, 'fixed', 3) + marks
            return _midi(octave, step, alt)
        else:
            ro, rs = self.ref
            octave = ro
            d = step - rs
            if d > 3:
                octave -= 1
            elif d < -3:
                octave += 1
            octave += marks
        self.ref = (octave, step)
        return _midi(octave, step, alt)


def walk(tokens, w, mult=F(1), out=None):
    """Play the token list through, writing notes into w.out."""
    i, n = 0, len(tokens)
    while i < n:
        kind, tok = tokens[i]
        if kind == 'cmd':
            name = tok[1:]
            if name == 'with':
                i = _skip_group(tokens, i + 1)
                continue
            if name == 'fixed':
                j = i + 1
                if j < n and tokens[j][0] == 'word':
                    p = _pitch_parts(tokens[j][1], w.deutsch)
                    if p:
                        w.fixed = 3 + p[2]
                    w.ref = None
                    j += 1
                i = j
                continue
            if name == 'transpose':
                i = _transpose(tokens, i, w, mult)
                continue
            if name in ('slashedGrace',):
                i = _skip_group(tokens, i + 1)
                continue
            if name == 'relative':
                j = i + 1
                if j < n and tokens[j][0] == 'word':
                    p = _pitch_parts(tokens[j][1], w.deutsch)
                    if p:
                        step, _, marks = p
                        w.ref = (3 + marks, step)
                    j += 1
                i = j
                continue
            if name in ('repeat',):
                i = _repeat(tokens, i, w, mult)
                continue
            if name in ('times', 'tuplet'):
                i = _tuplet(tokens, i, w, mult, name)
                continue
            if name in ('grace', 'acciaccatura', 'appoggiatura'):
                i = _skip_group(tokens, i + 1)
                continue
            if name == 'time':
                if i + 3 < n and tokens[i + 1][0] == 'num' and tokens[i + 3][0] == 'num':
                    w.times.append((w.t, int(tokens[i + 1][1]), int(tokens[i + 3][1])))
                i = _skip_setting(tokens, i + 1, name)
                continue
            if name == 'partial':
                k = i + 1
                if k < n and tokens[k][0] == 'num':
                    d = int(tokens[k][1]); k += 1
                    dots = 0
                    while k < n and tokens[k][0] == 'dot':
                        dots += 1; k += 1
                    ln = F(4, d) * (2 - F(1, 2 ** dots)) if dots else F(4, d)
                    if k + 1 < n and tokens[k][0] == 'other' and tokens[k][1] == '*' \
                            and tokens[k + 1][0] == 'num':
                        ln *= int(tokens[k + 1][1]); k += 2
                    w.pickup.append((w.t, ln))
                i = k
                continue
            if name in ('key', 'clef', 'tempo', 'mark', 'bar',
                        'set', 'unset', 'override', 'revert', 'tweak', 'change'):
                i = _skip_setting(tokens, i + 1, name)
                continue
            i += 1
            continue
        if kind == 'open':
            depth, j = 1, i + 1
            while j < n and depth:
                if tokens[j][0] == 'open':
                    depth += 1
                elif tokens[j][0] == 'close':
                    depth -= 1
                j += 1
            inner = tokens[i + 1:j - 1]
            if tok == '<<':
                # simultaneous voices: the first one carries the time here
                t0, ref0 = w.t, w.ref
                chunks, d2, k, start = [], 0, 0, 0
                for k, (kk, tt) in enumerate(inner):
                    if kk == 'open':
                        d2 += 1
                    elif kk == 'close':
                        d2 -= 1
                    elif kk == 'voicesep' and d2 == 0:
                        chunks.append(inner[start:k]); start = k + 1
                chunks.append(inner[start:])
                end = t0
                for ch in chunks:
                    w.t, w.ref = t0, ref0
                    walk(ch, w, mult)
                    end = max(end, w.t)
                w.t = end
                i = j
                continue
            walk(inner, w, mult)
            i = j
            continue
        if kind == 'close':
            i += 1
            continue
        if kind in ('word', 'chord', 'rest'):
            i = _note(tokens, i, w, mult)
            continue
        if kind == 'num':
            i += 1
            continue
        i += 1
    return w


def _skip_setting(tokens, i, name):
    """`\\time 3/4`, `\\key d \\major`, `\\clef treble`, `\\partial 8` and friends."""
    n = len(tokens)
    if name in ('set', 'unset', 'override', 'revert', 'tweak'):
        # `\set Staff.x = #'y`: the property and its value, and not a note after them
        while i < n and tokens[i][0] in ('ident', 'other', 'num', 'str', 'scm', 'frac', 'dot'):
            i += 1
        return i
    if name == 'tempo':
        j = i
        if j < n and tokens[j][0] == 'str':
            return j + 1
        while j < n and tokens[j][0] in ('num', 'other', 'word', 'dot') and j - i < 5:
            if tokens[j][0] == 'word' and len(tokens[j][1]) > 1:
                break
            j += 1
        return j
    if name == 'mark':
        j = i
        if j < n and tokens[j][0] == 'cmd':
            j += 1
            if j < n and tokens[j][0] == 'open':
                _, j = _group(tokens, j)
            return j
        return min(n, i + 1)
    take = {'time': 3, 'key': 2, 'clef': 1, 'partial': 2,
            'bar': 1, 'change': 2}.get(name, 1)
    return min(n, i + take)


def _skip_group(tokens, i):
    """The braced group at i, or the single note standing in for one."""
    n = len(tokens)
    if i < n and tokens[i][0] in ('word', 'chord', 'rest'):
        j = i + 1
        if j < n and tokens[j][0] == 'num':
            j += 1
        while j < n and tokens[j][0] == 'dot':
            j += 1
        return j
    if i < n and tokens[i][0] == 'open':
        depth, j = 1, i + 1
        while j < n and depth:
            if tokens[j][0] == 'open':
                depth += 1
            elif tokens[j][0] == 'close':
                depth -= 1
            j += 1
        return j
    return min(n, i + 1)


def _group(tokens, i):
    """The balanced group starting at i (which must be an `open`): (inner, next)."""
    n, depth, j = len(tokens), 1, i + 1
    while j < n and depth:
        if tokens[j][0] == 'open':
            depth += 1
        elif tokens[j][0] == 'close':
            depth -= 1
        j += 1
    return tokens[i + 1:j - 1], j


def _repeat(tokens, i, w, mult):
    """\\repeat volta N { body } \\alternative { {..} {..} } written out in playing order."""
    n = len(tokens)
    j = i + 1
    kind = ''
    if j < n and tokens[j][0] in ('ident', 'word', 'str'):
        kind = tokens[j][1].strip('"'); j += 1
    times = 2
    if j < n and tokens[j][0] == 'num':
        times = int(tokens[j][1]); j += 1
    if j >= n or tokens[j][0] != 'open':
        return j
    body, j = _group(tokens, j)
    alts = []
    if j < n and tokens[j][0] == 'cmd' and tokens[j][1] == '\\alternative':
        inner, j = _group(tokens, j + 1)
        k, d = 0, 0
        start = None
        while k < len(inner):
            if inner[k][0] == 'open':
                if d == 0:
                    start = k
                d += 1
            elif inner[k][0] == 'close':
                d -= 1
                if d == 0:
                    alts.append(inner[start + 1:k])
            k += 1
    if kind in ('unfold', 'volta', 'percent', 'tremolo', ''):
        reps = times if kind in ('unfold', 'volta') else 1
    else:
        reps = times
    for r in range(reps):
        ref0 = w.ref
        walk(body, w, mult)
        if alts:
            walk(alts[min(r, len(alts) - 1)], w, mult)
    return j


def _transpose(tokens, i, w, mult):
    """\\transpose from to { ... }: everything inside moves by that interval."""
    n = len(tokens)
    j = i + 1
    a = b = None
    if j < n and tokens[j][0] == 'word':
        a = _pitch_parts(tokens[j][1], w.deutsch); j += 1
    if j < n and tokens[j][0] == 'word':
        b = _pitch_parts(tokens[j][1], w.deutsch); j += 1
    if j < n and tokens[j][0] == 'open' and a and b:
        body, j = _group(tokens, j)
        shift = (_midi(3 + b[2], b[0], b[1]) - _midi(3 + a[2], a[0], a[1]))
        k0 = len(w.out)
        walk(body, w, mult)
        for nt in w.out[k0:]:
            nt.midi = [m + shift for m in nt.midi]
    elif j < n and tokens[j][0] == 'open':
        body, j = _group(tokens, j)
        walk(body, w, mult)
    return j


def _tuplet(tokens, i, w, mult, name):
    n = len(tokens)
    j = i + 1
    num = den = None
    if j < n and tokens[j][0] == 'num':
        num = int(tokens[j][1]); j += 1
        if j < n and tokens[j][0] == 'frac':
            j += 1
        if j < n and tokens[j][0] == 'num':
            den = int(tokens[j][1]); j += 1
    if j < n and tokens[j][0] == 'num':      # \tuplet 3/2 4 { ... }
        j += 1
    if num is None or den is None:
        return j
    f = F(num, den) if name == 'times' else F(den, num)
    if j < n and tokens[j][0] == 'open':
        body, j = _group(tokens, j)
        walk(body, w, mult * f)
    return j


def _note(tokens, i, w, mult):
    """One note, chord or rest with its duration, dots, tie and fingerings."""
    n = len(tokens)
    kind, tok = tokens[i]
    fing = []
    rest = False
    if kind == 'chord':
        inner = tok[1:-1]
        pitches = []
        for m in re.finditer(r"([a-h](?:is|es|s|f)*[',]*)(?:\s*-\s*(\d))?", inner):
            p = w.abs_pitch(m.group(1))
            if p is not None:
                pitches.append(p)
                if m.group(2):
                    fing.append(int(m.group(2)))
        midi = pitches
    elif tok in ('r', 'R', 's'):
        rest, midi = True, []
    else:
        p = w.abs_pitch(tok)
        if p is None:
            return i + 1
        midi = [p]
    j = i + 1
    dur = None
    if j < n and tokens[j][0] == 'num':
        dur = int(tokens[j][1]); j += 1
    dots = 0
    while j < n and tokens[j][0] == 'dot':
        dots += 1; j += 1
    if dur is not None:
        base = F(4, dur)
        w.dur = base * (2 - F(1, 2 ** dots)) if dots else base
    elif dots:
        w.dur = w.dur * (2 - F(1, 2 ** dots))
    scale = F(1)
    while j + 1 < n and tokens[j][0] == 'other' and tokens[j][1] == '*' and tokens[j + 1][0] == 'num':
        num = int(tokens[j + 1][1]); j += 2
        den = 1
        if j + 1 < n and tokens[j][0] == 'frac' and tokens[j + 1][0] == 'num':
            den = int(tokens[j + 1][1]); j += 2
        scale *= F(num, den)
    ln = w.dur * mult * scale
    if tok == 'R':
        ln = w.meter_len if getattr(w, 'meter_len', None) else ln
    # what hangs off the note: a tie, a fingering, an articulation, a dynamic
    tie = False
    k = j
    while k < n:
        kk, tt = tokens[k]
        if kk == 'tie':
            tie = True; k += 1; continue
        if kk == 'other' and tt in '-^_' and k + 1 < n:
            nx, nv = tokens[k + 1]
            if nx == 'num':
                v = int(nv)
                if tt == '-' and 1 <= v <= 5:
                    fing.append(v)
                k += 2; continue
            if nx in ('other', 'cmd', 'str', 'word') and len(nv) <= 2:
                k += 2; continue
            k += 1; continue
        if kk == 'cmd' and tt == '\\rest':
            if w.out:
                w.out[-1].rest = True
            k += 1; continue
        if kk == 'cmd' and tt[1:] not in ARG_CMDS:
            k += 1; continue
        if kk == 'scm':
            k += 1; continue
        break
    w.out.append(Note(0, w.t, midi, ln, tie, fing, rest))
    w.t += ln
    return max(j, k)


# ---------------------------------------------------------------- the whole score

def _time_sig(text):
    m = re.search(r'\\time\s+(\d+)\s*/\s*(\d+)', text)
    return (int(m.group(1)), int(m.group(2))) if m else (4, 4)


def _key(text):
    m = re.search(r'\\key\s+([a-h](?:is|es|s|f)*)\s*\\(major|minor)', text)
    return (m.group(1) + ' ' + m.group(2)) if m else ''


def _partial(text):
    m = re.search(r'\\partial\s+(\d+)(\.*)', text)
    if not m:
        return F(0)
    base = F(4, int(m.group(1)))
    d = len(m.group(2))
    return base * (2 - F(1, 2 ** d)) if d else base


def read(path, want=None):
    """The score at `path`: its voices, each a list of Notes with bar numbers."""
    raw, text, _ = gather(path)
    title, composer, source = _meta(raw)
    body = clean(text)
    deutsch = 'deutsch.ly' in raw
    meter = _time_sig(body)
    key = _key(body)
    bar_len = F(4 * meter[0], meter[1])
    pickup = _partial(body)

    # a score can define its own music functions in Scheme; nothing here can expand
    # them, so a voice that uses one is left unread rather than read wrongly
    funcs = set(re.findall(r'(?m)^\s*([A-Za-z][A-Za-z0-9]*)\s*=\s*#\(define-music-function', text))
    vars_ = variables(body)
    parts = {}
    unread = []
    got_times = None
    barlen = {}
    for name, src in vars_.items():
        if want and name not in want:
            continue
        if funcs and re.search(r'\\(' + '|'.join(sorted(funcs)) + r')\b', src):
            unread.append(name); continue
        if not re.search(r"[a-h](?:is|es)?[',]*\d", src) and not re.search(r'<[^<>]*>', src):
            continue                                   # no notes in it: \global and the like
        w = Walker(deutsch)
        w.meter_len = bar_len
        try:
            walk(_tok(src), w)
        except RecursionError:
            continue
        if not w.out:
            continue
        _bars(w, bar_len, pickup)
        parts[name] = w.out
        barlen.update(getattr(w, 'barlen', {}))
        if w.times and not got_times:
            got_times = list(w.times)
    sc = Score(parts, meter, key, title, composer, source)
    sc.barlen = barlen
    sc.unread = unread
    return sc


def _bars(w, bar_len, pickup):
    """Turn each note's place in the piece into a bar number and a place in the bar,
    following every change of time signature on the way."""
    marks = sorted(w.times)                      # (when, n, d)
    if marks and marks[0][0] > 0:
        marks.insert(0, (F(0), bar_len * 4, 4))
    lens = []
    if marks:
        for k, (when, n, d) in enumerate(marks):
            lens.append((when, F(4 * n, d)))
    else:
        lens = [(F(0), bar_len)]
    pk = w.pickup[0][1] if w.pickup else pickup
    shorten = {}
    for when, ln in w.pickup[1:]:
        shorten[when] = ln
    edges, bar, t = [], 1, F(0)
    end = max((nt.at + nt.len for nt in w.out), default=F(0))
    cur = lens[0][1]
    if pk:
        edges.append((t, bar, pk)); t += pk; bar += 1
    gi = 0
    while t <= end:
        while gi + 1 < len(lens) and lens[gi + 1][0] <= t:
            gi += 1
        cur = shorten.get(t, lens[gi][1])
        edges.append((t, bar, cur)); t += cur; bar += 1
        if len(edges) > 20000:
            break
    w.barlen = {b: ln for _, b, ln in edges}
    for nt in w.out:
        lo, hi = 0, len(edges) - 1
        while lo < hi:
            mid = (lo + hi + 1) // 2
            if edges[mid][0] <= nt.at:
                lo = mid
            else:
                hi = mid - 1
        t0, b, _ = edges[lo]
        nt.bar, nt.at = b, nt.at - t0


def check(score):
    """Bars that do not fill out: (part, bar, where it got to, where it should).

    A part can hold two voices at once, written `<< {..} \\\\ {..} >>`, so what matters
    is how far into the bar the music reaches, not what the durations add up to."""
    bad = []
    default = F(4 * score.meter[0], score.meter[1])
    BL = getattr(score, 'barlen', {})
    for name, notes in score.parts.items():
        by = {}
        for nt in notes:
            end = nt.at + nt.len
            if end > by.get(nt.bar, F(0)):
                by[nt.bar] = end
        hi = max(by) if by else 0
        for b in sorted(by):
            if b in (1, hi):
                continue                              # a pickup or a last bar may be short
            want = BL.get(b, default)
            if by[b] != want:
                bad.append((name, b, by[b], want))
    return bad
