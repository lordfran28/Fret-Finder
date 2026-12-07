"""What the left hand is asked for by a grip, and whether a hand can do it.

The frets in use take finger 1, 2, 3, 4 lowest first. At one fret a finger may lie
across several strings - but only across strings that are silent or stopped further up
the neck, because a string it crosses lower down would sound from under the finger
instead. Barring is a choice, not a must: where a finger cannot reach, the strings take
a finger each. The first finger lies right across the neck; the others reach about four
strings. More than four fingers, or a stretch wider than the hand at that height on the
neck, and no hand can hold the shape.

   fingers(f)  -> fewest fingers that hold it
   trouble(f)  -> [] or the reasons it is unholdable
"""
SPAN_OTHER = 3          # strings apart a finger other than the first can cover


def _runs(f, fr, idx, wide):
    """Fewest fingers for the strings `idx`, all stopped at fret `fr`."""
    n, i = 0, 0
    while i < len(idx):
        j = i
        while j + 1 < len(idx):
            a, b = idx[j], idx[j + 1]
            if not all(f[k] < 0 or f[k] > fr for k in range(a + 1, b)):
                break
            if not wide and b - idx[i] > SPAN_OTHER:
                break
            j += 1
        n += 1
        i = j + 1
    return n


def fingers(f):
    pressed = [(i, x) for i, x in enumerate(f) if isinstance(x, int) and x > 0]
    if not pressed:
        return 0
    frets = sorted({x for _, x in pressed})
    n = 0
    for fr in frets:
        idx = [i for i, x in pressed if x == fr]
        n += _runs(f, fr, idx, wide=(fr == frets[0]))
    return n


def reach(lo):
    """How many frets apart the hand can hold there, as the owner's own rule puts it:
    four frets below the 5th fret, five from there up, where the frets are narrower."""
    return 4 if lo >= 5 else 3


def trouble(f):
    fr = [x for x in f if isinstance(x, int) and x > 0]
    out = []
    n = fingers(f)
    if n > 4:
        out.append('%d fingers' % n)
    if fr and max(fr) - min(fr) > reach(min(fr)):
        out.append('stretch %d-%d' % (min(fr), max(fr)))
    return out


def fstr(f):
    big = any(isinstance(x, int) and x > 9 for x in f)
    return (' ' if big else '').join('x' if x < 0 else str(x) for x in f)
