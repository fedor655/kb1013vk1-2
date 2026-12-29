"""cone.py net depth : the logic that drives a wire, as paths of transistors from the supplies (series chains written with &, parallel ones on separate lines)"""
import sys
from nb2 import *
RAIL=vdd|vss
def paths(n,typ,lim=7):
    out=[]
    def walk(q,used,gs):
        if len(gs)>lim or len(out)>60: return
        for t in S.get(q,[]):
            if t in used or ty[t]!=typ: continue
            o=int(b[t] if a[t]==q else a[t]); g2=gs+[(int(g[t]),t)]
            if o in RAIL: out.append((nm(o),g2))
            elif not (o in G and o!=n and any(ty[u]!=typ for u in S.get(o,[]))): walk(o,used|{t},g2)
            else: out.append(("wire "+nm(o),g2))
    walk(n,frozenset(),[]); return out
def show(n,depth,seen):
    if n in seen or n in RAIL: return
    seen.add(n); print(f"-- {nm(n)}"); nxt=[]
    for typ in (0,1):
        for end,gs in paths(n,typ): print("   ",'pn'[typ],end,"<=",(" & ".join(('/' if typ==0 else '')+nm(q)+f"[T{t}]" for q,t in gs))); nxt+=[q for q,_ in gs]; nxt+=[int(end.split()[1].split('<')[0])] if end.startswith("wire") else []
    if depth>1:
        for q in dict.fromkeys(nxt): show(q,depth-1,seen)
if __name__=="__main__": show(int(sys.argv[1]),int(sys.argv[2]),set(map(int,sys.argv[3:])))
