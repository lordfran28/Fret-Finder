#!/usr/bin/env python3
"""Run a Mutopia score through LilyPond itself and get back every note as LilyPond reads it.

    python3 lydump.py SCORE.ly WORKDIR  ->  WORKDIR/dump.tsv (ffdump.ly's lines), WORKDIR/*.mid (LilyPond's own MIDI)

The score is copied with its folder, brought to the installed LilyPond's syntax with convert-ly, given
ffdump.ly, and every \\score is wrapped in \\unfoldRepeats so the repeats and their endings come out
written out, in playing order. Nothing in the music is touched.
"""
import os, re, shutil, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
try:
    import lilypond
    BIN = os.path.dirname(str(lilypond.executable()))
except Exception:
    BIN = ''
LILY = os.path.join(BIN, 'lilypond') if BIN else 'lilypond'
CONV = os.path.join(BIN, 'convert-ly') if BIN else 'convert-ly'


def patch(text):
    # the dumper, right after \version (or first thing)
    inc = '\\include "%s"\n' % os.path.join(HERE, 'ffdump.ly')
    m = re.search(r'\\version\s+"[^"]*"[^\n]*\n', text)
    text = text[:m.end()] + inc + text[m.end():] if m else inc + text
    # every \score { MUSIC ... } becomes \score { \unfoldRepeats MUSIC ... }
    n = len(re.findall(r'\\score\s*\{', text))
    text = re.sub(r'\\score\s*\{', lambda m: m.group(0) + ' \\unfoldRepeats ', text)
    return text, n


def run(src, work, subs=()):
    if os.path.isdir(work):
        shutil.rmtree(work)
    shutil.copytree(os.path.dirname(os.path.abspath(src)), work)
    name = os.path.basename(src)
    p = os.path.join(work, name)
    c = subprocess.run([sys.executable, CONV, '-e', name] if not os.access(CONV, os.X_OK) else [CONV, '-e', name],
                       cwd=work, capture_output=True, text=True)
    text = open(p, encoding='utf-8', errors='replace').read()
    for old, new in subs:                                  # pieces.py: a slip of the score's own text, put right and said there
        if hasattr(old, 'sub'):                             # a pattern: an old way of writing a command, everywhere it stands
            text, k = old.subn(new, text); assert k, ('not in the score', old.pattern)
            continue
        assert text.count(old) == 1, ('not once in the score', old)
        text = text.replace(old, new)
    text, n = patch(text)
    if '\\midi' not in text:
        sys.stderr.write('no \\midi block in %s\n' % name)
    open(p, 'w', encoding='utf-8').write(text)
    env = dict(os.environ, FF_OUT=os.path.join(work, 'dump.tsv'))
    r = subprocess.run([LILY, '-dno-print-pages', '-dno-point-and-click', '--loglevel=WARNING', name], cwd=work, env=env,
                       capture_output=True, text=True, timeout=900)
    log = (c.stderr or '')[-400:] + (r.stdout or '') + (r.stderr or '')
    open(os.path.join(work, 'lily.log'), 'w').write(log)
    return r.returncode, n, log


if __name__ == '__main__':
    rc, n, log = run(sys.argv[1], sys.argv[2])
    print('lilypond exit %d, %d score block(s)' % (rc, n))
    print(log[-1500:])
