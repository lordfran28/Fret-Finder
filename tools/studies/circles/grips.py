"""The diatonic circles in G major (Я вас любил's key), as seventh chords.
Drop-3 grips (root on the 6th or 5th string, two strings skipped between) and drop-2 grips on the top four strings."""
import sys, itertools
sys.path.insert(0, '/home/claude/fret-finder/tools')
import hand
X = -1
O6 = [40, 45, 50, 55, 59, 64]
PC = {'G': 7, 'A': 9, 'B': 11, 'C': 0, 'D': 2, 'E': 4, 'F#': 6}
# the key's seventh chords: root, quality (intervals of 3rd 5th 7th)
Q = {'maj7': (4, 7, 11), 'm7': (3, 7, 10), '7': (4, 7, 10), 'm7b5': (3, 6, 10)}
CH = {'Gmaj7': ('G', 'maj7'), 'Am7': ('A', 'm7'), 'Bm7': ('B', 'm7'), 'Cmaj7': ('C', 'maj7'), 'D7': ('D', '7'), 'Em7': ('E', 'm7'), 'F#m7b5': ('F#', 'm7b5')}
def pcs(name):
    r, q = CH[name]; r = PC[r]; return [r] + [(r + i) % 12 for i in Q[q]]
def notes(f): return [O6[i] + x for i, x in enumerate(f) if x >= 0]
def check(name, f):
    p = sorted(set(m % 12 for m in notes(f)))
    assert p == sorted(set(pcs(name))), (name, f, p)
    assert notes(f)[0] % 12 == pcs(name)[0] or name in TOP, (name, f)
    t = hand.trouble(f); assert not t, (name, f, t)
TOP = set()
# drop-3, root on the 6th string: R . 7 3 5 .   and root on the 5th string: . R . 7 3 5
def d3_6(name, fr):
    r, q = CH[name]; i3, i5, i7 = Q[q]; root = O6[0] + fr
    f = [fr, X, root + i7 - O6[2], root + 12 + i3 - O6[3], root + 12 + i5 - O6[4], X]; check(name, f); return f
def d3_5(name, fr):
    r, q = CH[name]; i3, i5, i7 = Q[q]; root = O6[1] + fr
    f = [X, fr, X, root + i7 - O6[3], root + 12 + i3 - O6[4], root + 12 + i5 - O6[5]]; check(name, f); return f
if __name__ == '__main__':
    for nm, fr in [('Gmaj7', 3), ('Am7', 5), ('Bm7', 7), ('Cmaj7', 8), ('D7', 10), ('Em7', 12), ('F#m7b5', 14), ('Gmaj7', 15)]:
        print('6th', nm, d3_6(nm, fr))
    for nm, fr in [('Gmaj7', 10), ('Cmaj7', 3), ('F#m7b5', 9), ('Bm7', 2), ('Em7', 7), ('Am7', 12), ('D7', 5)]:
        print('5th', nm, d3_5(nm, fr))
