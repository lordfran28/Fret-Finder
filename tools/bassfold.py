"""A bass note under a held chord goes into that chord's diagram.

His rule, 6 December 2026: "sometimes you have random diagrams with a single note on it
and you call that a run... it's confusing and hard to read and I end up not incorporating
it." Three notes is the shortest thing that counts as a run. One or two bass notes under a
chord that is still ringing are part of that chord's grip, not a run of their own.

This patches the page's own drawing code. It does not touch DATA, so every note sounds
exactly when it sounded before - only the picture changes. The folded notes are drawn in
the chord's diagram as hollow dots, and they keep their own marks, so they still light up
one at a time with the track.

    python3 tools/bassfold.py            # every page
    python3 tools/bassfold.py SLUG ...   # just these
    python3 tools/bassfold.py --check    # report, change nothing
"""
import sys, os, re, glob, json

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SONGS = os.path.join(ROOT, 'songs')

HELPER = r"""
  /* A run of one or two bass notes under a chord that is still ringing is not a run: it
     belongs in that chord's grip. Nothing here changes what sounds - only what is drawn. */
  function foldBass(steps, it) {
    var NS = (typeof NSTR === 'number') ? NSTR : 6;
    var raw = it[1] || [];
    var ns = raw.filter(function (p) {
      return Array.isArray(p) && p.length === 2 && typeof p[0] === 'number' && typeof p[1] === 'number';
    });
    if (!ns.length || ns.length !== raw.length || ns.length > 2) return false;
    if (!ns.every(function (p) { return p[0] >= NS - 2; })) return false;
    var last = steps[steps.length - 1];
    if (!last || last.k !== 'chord' || !last.f) return false;
    if (!ns.every(function (p) { var i = NS - p[0]; return i >= 0 && i < last.f.length; })) return false;
    last.mv = (last.mv || []).concat(ns.map(function (p) { return { s: p[0], f: p[1] }; }));
    return true;
  }
"""

A_STEPS = re.compile(
    r"if \(it\[0\] === 'R'\) steps\.push\((\{ k: 'run',[^\n]*?\})\);")

A_CHORD = "  function chordSVG(f, name) {\n"
C_CHORD = """  function chordSVG(f, name, mv) {
    mv = mv || [];
"""

# inside chordSVG: widen the fret window so a folded note is inside the frame
A_FRAME = ("    const played = f.filter(x => x > 0);\n"
           "    const { start, rows } = frame(played.length ? Math.min(...played) : 1, "
           "played.length ? Math.max(...played) : 1);\n")
C_FRAME = ("    const played = f.filter(x => x > 0).concat(mv.map(p => p.f).filter(x => x > 0));\n"
           "    const { start, rows } = frame(played.length ? Math.min(...played) : 1, "
           "played.length ? Math.max(...played) : 1);\n")

A_RET = ("    return `<svg class=\"dg\" viewBox=\"0 0 ${W} ${H}\" role=\"img\" "
         "aria-label=\"${esc(disp(name))}, ${fretStr(f)}\">${g}</svg>`;\n")
C_RET = """    mv.forEach(p => {
      const i = f.length - p.s, cx2 = L + i * SW;
      const cy2 = p.f === 0 ? T - 9 : T + (p.f - start + 0.5) * FH;
      g += `<circle class="mvdot" data-mark="${p.mark || ''}" cx="${cx2}" cy="${cy2}" r="6"/>`;
      if (mv.length > 1) g += `<text class="rnum mvn" x="${cx2}" y="${cy2 + 3.3}">${p.n}</text>`;
    });
""" + A_RET

A_STEPHTML = ('        html.push(`<div class="step${cls}" data-mark="${mk}-${col}">'
              '<span class="tag">${tag}</span><span class="sn">${esc(disp(st.name))}</span>'
              '${chordSVG(st.f, st.name)}<span class="sub">${fretStr(st.f)}</span></div>`);\n'
              '        col++;\n')
C_STEPHTML = """        const mvp = (st.mv || []).map((p, k) => ({ s: p.s, f: p.f, n: k + 1, mark: `${mk}-${col + 1 + k}` }));
        const marks2 = [`${mk}-${col}`].concat(mvp.map(p => p.mark)).join(' ');
        const bassTxt = mvp.length ? ' · bass ' + mvp.map(p => nn(runMidi(p.s, p.f))).join(' ') : '';
        html.push(`<div class="step${cls}" data-mark="${marks2}"><span class="tag">${tag}</span><span class="sn">${esc(disp(st.name))}</span>${chordSVG(st.f, st.name, mvp)}<span class="sub">${fretStr(st.f)}${bassTxt}</span></div>`);
        col += 1 + mvp.length;
"""

CSS_MARK = "svg .rnum {"
CSS_ADD = """svg circle.mvdot { fill: none; stroke: var(--accent); stroke-width: 2px; }
svg text.mvn { fill: var(--accent); font-weight: 800; }
"""


def data_of(html):
    i = html.find('const DATA = ')
    if i < 0:
        return None
    return json.JSONDecoder().raw_decode(html[i + len('const DATA = '):])[0]


def patch(path, check=False):
    h = open(path, encoding='utf-8').read()
    if 'function foldBass' in h:
        return 'already done'
    if A_CHORD not in h or A_STEPHTML not in h:
        return 'page code is a different shape - left alone'
    m = A_STEPS.search(h)
    if not m:
        return 'no run step to fold - left alone'
    if h.count(A_CHORD) != 1 or h.count(A_STEPHTML) != 1 or len(A_STEPS.findall(h)) != 1:
        return 'more than one place to patch - left alone'
    if A_FRAME not in h or A_RET not in h or CSS_MARK not in h:
        return 'diagram code is a different shape - left alone'

    before = data_of(h)

    out = h
    out = out.replace(A_CHORD, C_CHORD, 1)
    out = out.replace(A_FRAME, C_FRAME, 1)
    out = out.replace(A_RET, C_RET, 1)
    out = out.replace(A_STEPHTML, C_STEPHTML, 1)
    out = A_STEPS.sub(
        lambda mm: ("if (it[0] === 'R') { const __rs = %s; if (!foldBass(steps, it)) steps.push(__rs); }"
                    % mm.group(1)), out, count=1)
    out = out.replace(A_CHORD.replace('(f, name) {', '(f, name, mv) {'),
                      HELPER.rstrip('\n') + '\n' + A_CHORD.replace('(f, name) {', '(f, name, mv) {'), 1)
    out = out.replace(CSS_MARK, CSS_ADD + CSS_MARK, 1)

    after = data_of(out)
    if json.dumps(before, sort_keys=True) != json.dumps(after, sort_keys=True):
        return 'REFUSED: the song data would have changed'

    if not check:
        open(path, 'w', encoding='utf-8').write(out)
    return 'patched'


if __name__ == '__main__':
    args = [a for a in sys.argv[1:] if not a.startswith('--')]
    check = '--check' in sys.argv
    slugs = args or sorted(os.path.basename(os.path.dirname(x))
                           for x in glob.glob(os.path.join(SONGS, '*', 'index.html')))
    tally = {}
    for s in slugs:
        for f in ('index.html', 'eight.html'):
            p = os.path.join(SONGS, s, f)
            if not os.path.exists(p):
                continue
            r = patch(p, check)
            tally[r] = tally.get(r, 0) + 1
            if r not in ('patched', 'already done'):
                print('%-34s %-11s %s' % (s, f, r))
    print()
    for k, v in sorted(tally.items(), key=lambda kv: -kv[1]):
        print('%4d  %s' % (v, k))
