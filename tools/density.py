#!/usr/bin/env python3
"""density.py PAGE...  : how many diagrams a page makes him read. A question, not a limit: see the first rule in CLAUDE.md."""
import json,sys,re
def stats(p):
    h=open(p).read(); i=h.index('const DATA = ')+13; d,_=json.JSONDecoder().raw_decode(h[i:]); T=max(d['tracks'],key=lambda t:len(t['bars']))
    B=T['bars']; dg=0; runs=0; last=None; ch=0; names=set(); grips=set(); mult=0; dur=B[-1]['bt'][-1]-B[0]['bt'][0] if B[0].get('bt') else 0; sec=None
    for b in B:
        ks=0
        if b.get('sec')!=sec: sec=b.get('sec'); last=None
        for it in b.get('items',[]):
            if it[0]=='K':
                g=(it[1],tuple(it[2]))
                if g!=last: dg+=1; ch+=1; ks+=1
                last=g; names.add(it[1]); grips.add(g)
            elif it[0] in 'RP': runs+=1
        if ks>1: mult+=1
    return dict(bars=len(B),grips_drawn=dg,runs=runs,total=dg+runs,per_bar=round((dg+runs)/len(B),2),names=len(names),shapes=len(grips),bars_with_2plus=mult,sec_per_change=round(dur/max(1,ch),1))
if __name__=='__main__':
    for p in sys.argv[1:]:
        try: print(p.replace('/index.html','').split('/')[-1].ljust(42),stats(p))
        except Exception as e: print(p,'ERR',e)
