"""The chords of an 8-string page in playing order, from either page template.

   -> [ {bar, name, f (8 frets, index 0 = string 8), where} ]
"""
import json, re, os
SONGS = '/home/claude/fret-finder/songs/'


def data(slug, file='eight.html'):
    h = open(os.path.join(SONGS, slug, file), encoding='utf-8').read()
    i = h.index('const DATA = ') + len('const DATA = ')
    D, _ = json.JSONDecoder().raw_decode(h[i:])
    return h, D, i


def chords(D):
    """The chords of the arrangement the page actually draws: tracks[].bars[].items.
    `play` is a second, printed copy that can fall out of step with it, so it is only
    read when a page has no track bars at all."""
    out = []
    for t in (D.get('tracks') or []) if isinstance(D, dict) else []:
        for bi, b in enumerate(t.get('bars') or []):
            for it in b.get('items') or []:
                if not isinstance(it, list) or len(it) < 3:
                    continue
                if it[0] in ('C', 'K', 'T') and isinstance(it[2], list) and it[2]:
                    out.append(dict(bar=b.get('label'), name=it[1], f=list(it[2]),
                                    where='%s-%d' % (t.get('key', 'full'), bi)))
    if out:
        return out
    if isinstance(D, dict) and 'bars' in D:                    # newer template
        for b in D['bars']:
            for it in b.get('items') or []:
                if not isinstance(it, list) or not it:
                    continue
                if it[0] in ('C', 'K') and len(it) > 2 and isinstance(it[2], list):
                    out.append(dict(bar=b.get('n'), name=it[1], f=list(it[2]), where='items'))
    elif isinstance(D, dict) and 'play' in D:                  # older template
        for p in D['play']:
            for b in p['bars']:
                names = re.split(r'\s{2,}', (b.get('c') or '').strip())
                for k, f in enumerate(b.get('fs') or []):
                    out.append(dict(bar=b.get('n'),
                                    name=names[k] if k < len(names) else (names[-1] if names else ''),
                                    f=list(f), where='play'))
    return out
