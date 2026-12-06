"""Read a Mutopia LilyPond score into plain notes, so an arrangement can be built
from the printed page and not from memory.

    import mutopia_ly as ly
    ev = ly.part('Mandolin', open(path).read())     # [(bar, where in the bar, [midi], length)]

Lengths are in eighths and bar numbers start at 1. It carries LilyPond's implied
duration, reads chords in angle brackets, whole-bar rests and ties, and leaves
out appoggiaturas, which are ornaments inside the note they lean on rather than
notes of their own. Written for Mozart's canzonetta from Don Giovanni (KV 527),
and it reads the Sor, Giuliani, Carcassi and Bach scores in the same library.
"""
import re, os

SRC = None     # pass the file's text to part() instead
STEP = {'c': 0, 'd': 2, 'e': 4, 'f': 5, 'g': 7, 'a': 9, 'b': 11}
TOK = re.compile(r"""
    (?P<chord><[^>]*>) |
    (?P<note>\b[a-g](?:is|es|s|f)*[',]*) |
    (?P<rest>\bR|\br) |
    (?P<dur>\d+) |
    (?P<dot>\.) |
    (?P<tie>~) |
    (?P<bar>\|)
""", re.X)


def pitch(tok):
    """LilyPond absolute name to MIDI. c = C3 (so c' is middle C, 60)."""
    m = re.match(r"([a-g])((?:is|es|s|f)*)([',]*)", tok)
    if not m:
        return None
    base = STEP[m.group(1)]
    acc = m.group(2)
    base += 2 * acc.count('is') // 2 if False else 0
    base += acc.count('is') - acc.count('es')
    oct_ = 48 + 12 * (m.group(3).count("'") - m.group(3).count(","))
    return oct_ + base


def part(name, text=None):
    """[(bar, start-beat-in-bar, [midi...], length-in-eighths)] for one voice.

    6/8 here, so a bar is six eighths and the unit below is the eighth."""
    text = text if text is not None else open(SRC).read()   # SRC only for a quick try
    i = text.index(name + 'Notes')
    j = text.index('\n} \n', i) if '\n} \n' in text[i:i + 20000] else len(text)
    body = text[text.index('{', i) + 1: text.index('\n}', i)]
    body = re.sub(r'%[^\n]*', ' ', body)                  # bar-number comments
    # an appoggiatura is an ornament sung inside the note it leans on, so it is
    # not a note of its own here
    body = re.sub(r'\\appoggiatura\s+\S+', ' ', body)
    body = re.sub(r'\\(set|unset|override)[^\n]*', ' ', body)
    body = re.sub(r'\\[a-zA-Z]+', ' ', body)              # \pizz and the rest
    body = body.replace('[', ' ').replace(']', ' ').replace('(', ' ').replace(')', ' ')
    body = body.replace('!', '').replace('^', ' ').replace('markup', ' ')
    out, pos, bar = [], 0.0, 1
    last = 2.0                                            # the running duration, LilyPond style
    k = 0
    for m in TOK.finditer(body):
        pass
    toks = _split(body)
    for pitches, dur, dotted, tie, whole_rest in toks:
        if whole_rest:
            out.append((bar, 0.0, [], 6.0))
            bar += 1; pos = 0.0
            continue
        length = 8.0 / dur * (1.5 if dotted else 1.0)      # in eighths
        out.append((bar, pos, pitches, length, tie))
        pos += length
        while pos >= 6.0 - 1e-9:
            pos -= 6.0
            bar += 1
    return out


def _split(body):
    """Walk the note list, carrying LilyPond's implied duration."""
    out = []
    dur, dotted = 8, False
    i = 0
    toks = re.findall(r"<[^>]*>[\d.~]*|\bR[\d.]*|\br[\d.]*|[a-g](?:is|es)*[',]*[\d.~]*", body)
    for t in toks:
        tie = t.endswith('~')
        t = t.rstrip('~')
        mdur = re.search(r'(\d+)(\.*)$', t)
        if mdur:
            dur = int(mdur.group(1)); dotted = bool(mdur.group(2))
            head = t[:mdur.start()]
        else:
            head = t
            dotted = dotted if head.startswith('R') else dotted
        if head.startswith('R'):
            out.append(([], dur, dotted, False, True)); continue
        if head.startswith('r'):
            out.append(([], dur, dotted, False, False)); continue
        if head.startswith('<'):
            ps = [pitch(x) for x in re.findall(r"[a-g](?:is|es)*[',]*", head[1:-1])]
            out.append(([p for p in ps if p is not None], dur, dotted, tie, False))
        else:
            p = pitch(head)
            out.append(([p] if p is not None else [], dur, dotted, tie, False))
    return out


NAMES = ['C', 'C♯', 'D', 'E♭', 'E', 'F', 'F♯', 'G', 'A♭', 'A', 'B♭', 'B']
def nm(m):
    return NAMES[m % 12] + str(m // 12 - 1)
