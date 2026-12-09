#!/usr/bin/env python3
"""Put a classical tab page (built with tabpage.py) on a song's own page, so the song opens in tab.

    python3 tools/tabpage/to_song.py TAB.html songs/SLUG/OUT.html --tuning 38,45,... (--eight NAME | --six NAME)
        [--also "LABEL=FILE"]

--eight NAME  this is the 6-string page; NAME is its 8-string page (meta ff-eight)
--six NAME    this is the 8-string page; NAME is its 6-string page (meta ff-six)
--also        a link at the bottom of the page to another version of the song (the chord-diagram page, say)

The page gets Fret Finder's colours and type (assets/shelf.css), the way back to the songs and the 8-strings box
(assets/eight.js, which needs header.ff-shelf); the tab page plays and lights itself, so none of the arrangement
pages' scripts are added."""
import argparse, html as H, re, sys

ap = argparse.ArgumentParser()
ap.add_argument('tab'); ap.add_argument('out'); ap.add_argument('--tuning', required=True)
g = ap.add_mutually_exclusive_group(required=True); g.add_argument('--eight'); g.add_argument('--six')
ap.add_argument('--also', action='append', default=[])
a = ap.parse_args()
s = open(a.tab, encoding='utf-8').read()
tun = [int(x) for x in a.tuning.split(',')]
meta = (f'<meta name="ff-eight" content="{a.eight}">' if a.eight else f'<meta name="ff-six" content="{a.six}">')
head = (meta + f'<script>window.FF_TUNING = {tun};</script><script src="../../assets/eight.js"></script>'
        '<link rel="stylesheet" href="../../assets/shelf.css">')
assert '</head>' in s and 'ff-eight' not in s and 'ff-six' not in s
s = s.replace('</head>', head + '</head>', 1)
bar = '<header class="ff-shelf"><a href="../../">&larr; Fret Finder</a><span class="ff-mark">Guitar</span></header>'
m = re.search(r'<body[^>]*>', s)
s = s[:m.end()] + bar + s[m.end():]
if a.also:
    links = ' '.join(f'<a href="{H.escape(f)}">{H.escape(l)}</a>' for l, f in (x.split('=', 1) for x in a.also))
    k = s.index('</section>', s.index('<section class="more">'))
    s = s[:k] + f'    <p class="foot">{links}</p>\n  ' + s[k:]
open(a.out, 'w', encoding='utf-8').write(s)
print(a.out, len(s))
