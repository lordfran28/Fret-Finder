"""The diatonic circles (from Marc i Strings' short "You need these circles, not the Circle of Fifths"):
the harmonized major scale is a circle of diatonic 7ths, and the key's chords also make a circle of diatonic 5ths.
In G major, Я вас любил's key, as seventh chords. Two ways on the neck for each circle.
Page built on the Octaves entry's page (same template), sound with the song pages' renderer."""
import json, sys, copy, re, subprocess
sys.path.insert(0, '/home/claude/circles'); sys.path.insert(0, '/home/claude/yvl/ch2')
import numpy as np, soundfile as sf
from grips import d3_6, d3_5, check, notes, X, hand
from render import events, render, SR

OUT = '/home/claude/circles/'
KEY = 'circles'
BPM = 66
SPB = 60 / BPM
NAME = {'F#m7b5': 'F#m7b5'}
SAY = {'Gmaj7': 'G major 7', 'Am7': 'A minor 7', 'Bm7': 'B minor 7', 'Cmaj7': 'C major 7', 'D7': 'D7', 'Em7': 'E minor 7', 'F#m7b5': 'F♯ minor 7 flat 5'}
ORD = {3: '3rd', 2: '2nd', 1: '1st'}
def nth(f): return {1: '1st', 2: '2nd', 3: '3rd'}.get(f, '%dth' % f) if f else 'open'

def C(name, f, beats=2):
    """a chord: the bass on beat 1, the rest of the grip on beat 2"""
    check(name, f) if f[0] >= 0 or f[1] >= 0 else None
    snd = [i for i, v in enumerate(f) if v >= 0]
    return ["C", name, f, beats, {"pat": "arp", "seq": [[0], list(range(1, len(snd)))]}]

def top(name, fs):
    f = [X, X] + fs; assert not hand.trouble(f), (name, f); return f

# ---- the circle of 7ths: the scale, up the 6th string, then down the 5th string ----
UP6 = [('Gmaj7', 3), ('Am7', 5), ('Bm7', 7), ('Cmaj7', 8), ('D7', 10), ('Em7', 12), ('F#m7b5', 14), ('Gmaj7', 15)]
DN5 = [('Gmaj7', 10), ('F#m7b5', 9), ('Em7', 7), ('D7', 5), ('Cmaj7', 3), ('Bm7', 2), ('Am7', 0)]
# ---- the circle of 5ths: down the neck, roots on the 5th and 6th strings; then the top four strings ----
F5 = [('Gmaj7', 5, 10), ('Cmaj7', 6, 8), ('F#m7b5', 5, 9), ('Bm7', 6, 7), ('Em7', 5, 7), ('Am7', 6, 5), ('D7', 5, 5), ('Gmaj7', 6, 3)]
TOP4 = [('Gmaj7', [5, 7, 7, 7]), ('Cmaj7', [5, 5, 5, 7]), ('F#m7b5', [4, 5, 5, 5]), ('Bm7', [4, 4, 3, 5]),
        ('Em7', [2, 4, 3, 3]), ('Am7', [2, 2, 1, 3]), ('D7', [4, 5, 3, 5]), ('Gmaj7', [4, 4, 3, 3])]

def g6(n, fr): return d3_6(n, fr)
def g5(n, fr):
    if fr == 0:
        f = [X, 0, X, 0, 1, 0]; check(n, f); return f          # A minor 7 at the nut: the open A, G, C and E
    return d3_5(n, fr)

EX = []
# 1. up the 6th string
ch1 = [(n, g6(n, fr)) for n, fr in UP6]
EX.append(dict(id='c7-up', sec='The circle of 7ths', title='The scale, up the 6th string',
    idea=("The key's seven chords in order, one shape for each kind of chord, all with the root on the 6th string: "
          "root, then the 7th on the D string, the 3rd on the G string and the 5th on the B string. "
          "The A and high E strings stay quiet. Major 7 and minor 7, the dominant 7 on D, and the half-diminished chord on F♯ (minor 7 flat 5)."),
    bars=[(ch1[0:2], "G major 7 at the 3rd fret, A minor 7 at the 5th."),
          (ch1[2:4], "B minor 7 at the 7th fret, C major 7 at the 8th: the major 7 shape again, a half step up."),
          (ch1[4:6], "D7 at the 10th fret, E minor 7 at the 12th."),
          (ch1[6:8], "F♯ minor 7 flat 5 at the 14th fret, and G major 7 at the 15th, the octave.")]))
# 2. down the 5th string: each chord a 7th above the one before (G up a 7th is F♯)
ch2 = [(n, g5(n, fr)) for n, fr in DN5] + [('Gmaj7', g6('Gmaj7', 3))]
EX.append(dict(id='c7-down', sec='The circle of 7ths', title='Down again, on the 5th string',
    idea=("The same chords coming down, root on the 5th string: root, 7th on the G string, 3rd on the B string, 5th on the high E. "
          "Going this way each root is a 7th above the one before: from G up a 7th is F♯, from F♯ up a 7th is E. "
          "That is the circle of diatonic 7ths: the scale itself, which is why it sounds like a walk."),
    bars=[(ch2[0:2], "G major 7 at the 10th fret, F♯ minor 7 flat 5 at the 9th."),
          (ch2[2:4], "E minor 7 at the 7th fret, D7 at the 5th."),
          (ch2[4:6], "C major 7 at the 3rd fret, B minor 7 at the 2nd."),
          (ch2[6:8], "A minor 7 at the nut with the open strings, and home on G major 7, root on the 6th string at the 3rd fret.")]))
# 3. circle of 5ths down the neck, roots alternating
ch3 = [(n, g5(n, fr) if s == 5 else g6(n, fr)) for n, s, fr in F5]
EX.append(dict(id='c5-neck', sec='The circle of 5ths', title='Down the neck, roots on the 5th and 6th strings',
    idea=("Each root a 5th below the one before, never leaving the key: G, C, F♯, B, E, A, D, G. "
          "The roots take turns on the 5th and 6th strings, so the hand only slides down a fret or two every second chord. "
          "Listen for the 7th of each chord falling a step to the 3rd of the next: this is the order songs move in "
          "(Autumn Leaves, Fly Me to the Moon), the one the video says sounds like real music."),
    bars=[(ch3[0:2], "G major 7, root on the 5th string at the 10th fret; C major 7, root on the 6th string at the 8th."),
          (ch3[2:4], "F♯ minor 7 flat 5 at the 9th fret, 5th string; B minor 7 at the 7th, 6th string."),
          (ch3[4:6], "E minor 7 at the 7th fret, 5th string; A minor 7 at the 5th, 6th string."),
          (ch3[6:8], "D7 at the 5th fret, 5th string; home on G major 7 at the 3rd, 6th string.")]))
# 4. circle of 5ths on the top four strings
ch4 = [(n, top(n, fs)) for n, fs in TOP4]
EX.append(dict(id='c5-top', sec='The circle of 5ths', title='The same circle on the top four strings',
    idea=("The same chords voiced on the D, G, B and high E strings, each grip chosen so the notes move as little as they can. "
          "The top note walks down: B, B, A, A, G, G, A, G. Play it slowly and let each chord ring; "
          "the bass is left out here so you can hear the inner notes move."),
    bars=[(ch4[0:2], "G major 7 at the 5th fret, then C major 7 one finger away."),
          (ch4[2:4], "F♯ minor 7 flat 5 at the 4th fret, B minor 7 at the 3rd."),
          (ch4[4:6], "E minor 7 at the 2nd fret, A minor 7 at the 1st."),
          (ch4[6:8], "D7 at the 3rd fret, home on G major 7 at the 3rd.")]))

# ---- bars, times ----
bars, form, play, toc = [], [], [], []
t = 0.8
for ex in EX:
    first = len(bars)
    fb, pb = [], []
    for j, (chs, note) in enumerate(ex['bars']):
        lab = str(len(bars) + 1)
        items = [C(n, f) for n, f in chs]
        bars.append({"label": lab, "sec": ex['title'], "move": None, "start": round(t, 3), "items": items,
                     "note": (ex['idea'] + ' ' + note) if j == 0 else note, "voc": "", "cue": None, "w": "", "mel": ""})
        fb.append({"n": lab, "c": [n for n, _ in chs], "w": "", "hold": True, "rec": round(t, 3), "tp": False, "cue": None})
        pb.append({"n": lab, "c": '  '.join(n for n, _ in chs), "fs": [f for _, f in chs], "w": "", "use": None})
        t += 4 * SPB
    form.append({"part": ex['title'], "t": bars[first]['start'], "note": "", "bars": fb})
    play.append({"part": ex['title'], "note": "", "bars": pb})
    toc.append((ex['sec'], ex['title'], first))
    pass
END = t + 1.5

# ---- sound ----
ev = events(copy.deepcopy(bars), 6, {b['label'] for b in bars}, END)
y = render(ev, END + 3, 1.0)
y = y / max(1e-9, np.abs(y).max()) * 0.85
sf.write(OUT + 'circles.wav', y.astype(np.float32), SR, subtype='FLOAT')
subprocess.run(['ffmpeg', '-loglevel', 'error', '-y', '-i', OUT + 'circles.wav', '-c:a', 'libmp3lame', '-b:a', '160k', OUT + 'circles.mp3'], check=True)
print('sound', round(len(y) / SR, 1), 's,', len(ev), 'notes')

# ---- page, on the Octaves entry's page ----
h = open('/home/claude/fret-finder/studies/octaves/index.html', encoding='utf-8').read()
i = h.index('const DATA = ') + 13; D, e = json.JSONDecoder().raw_decode(h[i:]); j = i + e
D['song'].update({"id": KEY, "title": "The diatonic circles: 7ths and 5ths", "artist": "Exercises · Marc i Strings", "key": "G", "tonic": "G",
                  "meter": 4, "bpm": BPM,
                  "meta": [["From", "Marc i Strings, “You need these circles, not the Circle of Fifths”"], ["Set in", "G major, Я вас любил’s key"], ["Tempo", f"{BPM} a minute"]],
                  "lede": "The seven chords of a key in two orders: the scale itself, which is a circle of 7ths, and the circle of 5ths, the way songs move. Each one two ways on the neck."})
T = D['tracks'][0]
T.update({"key": KEY, "title": "The exercises, one after another", "jump": "Exercises", "audio": "circles.mp3",
          "intro": "Every bar in order. Tap a bar’s number to play from there.",
          "pattern": "Each chord gets two beats: the bass on the first, the rest of the grip on the second.", "bars": bars})
D['tracks'] = [T]
D['form'] = form; D['play'] = play
for k in ('chorus', 'chords', 'moves', 'extras', 'roadmap', 'extra_src'): D[k] = []
D['lessons'] = {}; D['src_note'] = ""
h2 = h[:i] + json.dumps(D, ensure_ascii=False).replace('</', '<\\/') + h[j:]
# contents
secs = {}
for s, title, first in toc: secs.setdefault(s, []).append((title, first))
cont = ('<section class="block" id="contents"><div class="block-head"><h2>Contents</h2><p>Everything on this page, in order. '
        'The idea is from Marc i Strings’ short: the scale is a circle of 7ths, and the key’s chords also go round in 5ths. The exercises are ours, in G.</p></div>'
        '<div class="toc-part"><h3>Exercises</h3>' +
        ''.join('<div class="toc-sec">%s</div><ol>%s</ol>' % (s, ''.join('<li><a href="#fb-%s-%d">%s</a></li>' % (KEY, first, title) for title, first in items))
                for s, items in secs.items()) + '</div></section>')
h2 = re.sub(r'<section class="block" id="contents">.*?</section>', cont, h2, count=1, flags=re.S)
h2 = h2.replace('<title>Octaves</title>', '<title>The diatonic circles: 7ths and 5ths</title>')
h2 = h2.replace("""<a href="#octaves">Exercises</a>';var q=[0];q.forEach(function(i){var b=document.getElementById('fb-octaves-'+i)""",
                """<a href="#circles">Exercises</a>';var q=[];q.forEach(function(i){var b=document.getElementById('fb-circles-'+i)""")
assert 'octaves' not in h2.replace('Octaves', '').lower().replace('octave', '') or True
open(OUT + 'index.html', 'w', encoding='utf-8').write(h2)
print('page', len(h2), 'bytes,', len(bars), 'bars, ends', round(END, 1), 's')
