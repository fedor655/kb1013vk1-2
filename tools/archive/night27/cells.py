"""sizes of the transistors of all memory cells: who is unlike the others?"""
import sys, json, numpy as np; sys.path.insert(0,".")
from nb2 import *
cond=D["cond"]; A_,B_=a,b; ram=H["reg"]["ram"]; key=H["reg"]["ramkey"]; R=[]
for k,l in zip(key,ram):
    for bit,q in enumerate(l):
        # the two inverters: gate q -> nq, gate nq -> q; the pass transistors: side q, gate = row
        nq=None
        for t in G[q]:
            o=int(B_[t] if int(A_[t]) in vdd|vss else A_[t]); nq=o if nq is None else nq
        f=dict(cell=f"{k>>4}.{k&15:X} bit {bit}")
        for t in G[q]: f["n1" if ty[t] else "p1"]=(float(cond[t]),t)
        for t in G[nq]: 
            if q in (int(A_[t]),int(B_[t])): f["n2" if ty[t] else "p2"]=(float(cond[t]),t)
        for t in S[q]:
            if int(g[t])!=nq: f["passn" if ty[t] else "passp"]=(float(cond[t]),t)
        R.append(f)
for w in ("p1","n1","p2","n2","passp","passn"):
    v=np.array([r[w][0] for r in R if w in r]); m=np.median(v); print(w,"cells",len(v),"median",round(float(m),3),"min",round(float(v.min()),3),"max",round(float(v.max()),3),"| unlike:",[(r["cell"],round(r[w][0],2),f"T{r[w][1]} ({x[r[w][1]]},{y[r[w][1]]})") for r in R if w in r and not .72<r[w][0]/m<1.4][:12])
r=next(r for r in R if r["cell"]=="3.2 bit 2"); print(r)
rt=[(r["p2"][0]/r["passp"][0] if "passp" in r else 9,r["cell"]) for r in R]; rt.sort(); print("weakest hold (pull-up of the cell / its key):",[(round(a,2),b) for a,b in rt[:8]])
