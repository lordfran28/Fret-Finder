#!/usr/bin/env python3
"""How much of a LilyPond library this reader gets right.

    python3 tools/ly_score_check.py DIR            every guitar score under DIR
    python3 tools/ly_score_check.py FILE.ly        one score, with its bad bars

A score counts as clean when every bar of every voice fills out its time signature.
That is the only check that can be made without the printed page in front of you, and
it catches nearly everything a reader gets wrong.
"""
import os
import subprocess
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import ly_score as L


def one(path, verbose=True):
    s = L.read(path)
    bad = L.check(s)
    if verbose:
        print('%s — %s, %s, %d bars, %d voices'
              % (s.title or os.path.basename(path), s.composer or '?', s.key or '?',
                 s.bars(), len(s.parts)))
        for name, notes in s.parts.items():
            print('   %-16s %4d notes' % (name, len(notes)))
        for b in bad[:20]:
            print('   bar %-4s of %-14s reaches %s, should reach %s' % (b[1], b[0], b[2], b[3]))
        if len(bad) > 20:
            print('   ... and %d more' % (len(bad) - 20))
    return s, bad


def sweep(root):
    files = subprocess.run(['grep', '-rl', '--include=*.ly',
                            'mutopiainstrument.*[Gg]uitar', root],
                           capture_output=True, text=True).stdout.split()
    clean = near = bad = err = skipped = 0
    for f in files:
        try:
            s = L.read(f)
            if getattr(s, 'unread', None):
                skipped += 1
            if not s.parts:
                err += 1; continue
            b = L.check(s)
            if not b:
                clean += 1
            elif len(b) <= max(2, s.bars() * 0.05):
                near += 1
            else:
                bad += 1
        except Exception:
            err += 1
    print('%d scores: %d read clean, %d all but a bar or two, %d with more wrong, '
          '%d with a voice in their own Scheme, %d unread'
          % (len(files), clean, near, bad, skipped, err))


if __name__ == '__main__':
    arg = sys.argv[1] if len(sys.argv) > 1 else '.'
    (sweep if os.path.isdir(arg) else one)(arg)
