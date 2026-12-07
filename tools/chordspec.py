"""Chord names as they appear on the shelf -> the notes they ask for."""
import re

PCN = {'C':0,'C#':1,'Db':1,'D':2,'D#':3,'Eb':3,'E':4,'F':5,'F#':6,'Gb':6,
       'G':7,'G#':8,'Ab':8,'A':9,'A#':10,'Bb':10,'B':11}
NAMES = ['C','C♯','D','E♭','E','F','G♭','G','A♭','A','B♭','B']

def plain(n):
    return str(n).replace('♭','b').replace('♯','#')

# quality -> (all tones, the ones that must be there)
QUAL = [
    ('dim7',     {0,3,6,9},      {0,3,6,9}),
    ('m7b5',     {0,3,6,10},     {0,3,6,10}),
    ('dim',      {0,3,6},        {0,3,6}),
    ('maj9',     {0,4,7,11,2},   {0,4,11}),
    ('maj7',     {0,4,7,11},     {0,4,11}),
    ('m9',       {0,3,7,10,2},   {0,3,10}),
    ('m11',      {0,3,7,10,5},   {0,3,10}),
    ('m7',       {0,3,7,10},     {0,3,10}),
    ('m6',       {0,3,7,9},      {0,3,9}),
    ('mmaj7',    {0,3,7,11},     {0,3,11}),
    ('m',        {0,3,7},        {0,3,7}),
    ('7b9',      {0,4,7,10,1},   {0,4,10,1}),
    ('7#9',      {0,4,7,10,3},   {0,4,10,3}),
    ('7b5',      {0,4,6,10},     {0,4,6,10}),
    ('7#5',      {0,4,8,10},     {0,4,8,10}),
    ('7#11',     {0,4,7,10,6},   {0,4,10,6}),
    ('13',       {0,4,7,10,9},   {0,4,10,9}),
    ('11',       {0,7,10,5,2},   {0,10,5}),
    ('9',        {0,4,7,10,2},   {0,4,10,2}),
    ('7sus4',    {0,5,7,10},     {0,5,10}),
    ('7',        {0,4,7,10},     {0,4,7,10}),
    ('6/9',      {0,4,7,9,2},    {0,4,9}),
    ('69',       {0,4,7,9,2},    {0,4,9}),
    ('6',        {0,4,7,9},      {0,4,9}),
    ('sus4',     {0,5,7},        {0,5,7}),
    ('sus2',     {0,2,7},        {0,2,7}),
    ('add9',     {0,4,7,2},      {0,4,7}),
    ('aug',      {0,4,8},        {0,4,8}),
    ('5',        {0,7},          {0,7}),
    ('',         {0,4,7},        {0,4,7}),
]

def read(name):
    """-> dict(root, bass, all, need, label) or None."""
    s = plain(name).strip()
    if not s or s == 'rest':
        return None
    bass = None
    if '/' in s:
        s, b = s.split('/', 1)
        b = b.strip()
        if b in PCN:
            bass = PCN[b]
    m = re.match(r'^([A-G](?:#|b)?)', s)
    if not m:
        return None
    root = PCN[m.group(1)]
    q = s[m.end():].strip()
    q = q.replace('maj', 'maj').replace('M7', 'maj7').replace('ø', 'm7b5')
    for tag, allt, need in QUAL:
        if q == tag or (tag and q.startswith(tag) and len(tag) >= 2):
            return dict(root=root, bass=bass if bass is not None else root,
                        all={(root + i) % 12 for i in allt},
                        need={(root + i) % 12 for i in need},
                        label=str(name))
    return dict(root=root, bass=bass if bass is not None else root,
                all={(root + i) % 12 for i in (0, 4, 7)},
                need={(root + i) % 12 for i in (0, 4, 7)},
                label=str(name))
