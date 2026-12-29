"""nb.py net|x,y ... : what hangs on a wire (numbers of the page's netlist)"""
import sys, os, json, re, collections, numpy as np
sys.path.insert(0,os.path.join(os.path.dirname(os.path.abspath(__file__)),"../night26")); from prep import load
import os; P=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../../")
H,D=load(); nd=H["nd"]; g,a,b,ty,x,y=(D[k].astype(int) for k in ("gate","a","b","type","x","y")); vdd=set(D["vdd"].tolist()); vss=set(D["vss"].tolist()); NM=json.loads(re.search(r"window.NAMES=(.*);\s*$",open(P+"live/data/names.js",encoding="utf8").read(),re.S).group(1)); names={int(k):v for k,v in NM["nets"].items()}; io=D["io"].tolist()
def nm(n): return "VDD" if n in vdd else "VSS" if n in vss else f"{n}" + (f"<{names[n][:34]}>" if n in names else "")
def dev(px,py): i=int(np.hypot(x-px,y-py).argmin()); return i
def show(n,lim=40):
    print(f"== net {nm(n)}  io {[i for i,q in enumerate(io) if q==n]}")
    G=[t for t in range(len(g)) if g[t]==n]; S=[t for t in range(len(g)) if n in (a[t],b[t])]
    for w,L in (("gate of",G),("side of",S)):
        for t in L[:lim]: o=(f"{nm(a[t])} - {nm(b[t])}" if w=="gate of" else f"other side {nm(b[t] if a[t]==n else a[t])}  gate {nm(g[t])}"); print(f"   {w} T{t} {'np'[1-ty[t]]} ({x[t]},{y[t]}) {o}")
        if len(L)>lim: print("   ... all",len(L))
if __name__=="__main__":
    for q in sys.argv[1:]:
        if "," in q: px,py=map(float,q.split(",")); t=dev(px,py); print(f"## T{t} {'np'[1-ty[t]]} ({x[t]},{y[t]}) gate {nm(g[t])} sides {nm(a[t])} {nm(b[t])}"); show(g[t])
        else: show(int(q))
