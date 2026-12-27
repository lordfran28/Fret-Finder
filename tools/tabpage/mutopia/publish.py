#!/usr/bin/env python3
"""Put built pieces into the Classical section (tools/classical.py add), each only if its report and page test are clean.

    python3 publish.py SLUG [SLUG ...]
"""
import json, os, subprocess, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import pieces as P, build
OUT = '/home/claude/mutopia/out'
ROOT = os.path.normpath(os.path.join(HERE, '..', '..', '..'))
SHORT = {'CC-BY-SA-4.0': 'CC BY-SA 4.0', 'CC-BY-4.0': 'CC BY 4.0', 'CC0-1.0': 'CC0 1.0 (public domain)'}
for slug in sys.argv[1:]:
    cfg = P.PIECES[slug]
    rep = json.load(open(os.path.join(OUT, slug, 'report.json'))); pt = json.load(open(os.path.join(OUT, slug, 'pagetest.json')))
    assert not rep['problems'] and pt['ok'], (slug, rep['problems'], pt)
    assert os.path.getmtime(os.path.join(OUT, slug, 'pagetest.json')) >= os.path.getmtime(os.path.join(OUT, slug, 'page.html')), 'test the page again'
    source = 'Mutopia Project, %s: %s. %s.' % (rep['mutopia'], rep['credit'], SHORT[rep['license']])
    subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'classical.py'), 'add', os.path.join(OUT, slug, 'page.html'), slug, cfg['title'],
                    '--composer', cfg['title'].split(' – ')[0], '--what', 'Solo guitar', '--source', source], check=True, cwd=ROOT)
