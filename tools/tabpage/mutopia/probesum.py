import json, sys
for l in open(sys.argv[1]):
    r=json.loads(l)
    rv=r.get('review') or {}
    ok = not r.get('error') and r.get('diff')==0 and r.get('lens')==0 and r.get('scores')==1 and rv.get('grip')==0 and not r.get('lostgrace')
    print('OK ' if ok else '-- ', r['ly'].split('/')[-1][:28].ljust(28), r.get('notes'), 'bars',r.get('bars'), r.get('barlens'), 'd',r.get('diff'),r.get('lens'),'sc',r.get('scores'),'gr',r.get('grace'),r.get('lostgrace'), r.get('arts'), 'cut',rv.get('cut'),'grip',rv.get('grip'),'mk',rv.get('marks'), 'mf',r.get('maxfret'), 'lo',r.get('lo'), (r.get('error') or '')[:70])
