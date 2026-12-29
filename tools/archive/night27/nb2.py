"""nb2.py net ... : short view: for every wire its drivers (transistors with this wire as a side) and the gates it works"""
import sys
from nb import *
G={}; S={}
for t in range(nd): G.setdefault(int(g[t]),[]).append(t); S.setdefault(int(a[t]),[]).append(t); S.setdefault(int(b[t]),[]).append(t)
def line(t,n=None): o=int(b[t] if a[t]==n else a[t]); return f"T{t}{'pn'[ty[t]]}({x[t]},{y[t]}) g={nm(int(g[t]))} -> {nm(o)}"
if __name__=="__main__":
    for q in map(int,sys.argv[1:]):
        print(f"== {nm(q)}  gates {len(G.get(q,[]))} sides {len(S.get(q,[]))}")
        for t in S.get(q,[])[:14]: print("    side",line(t,q))
        for t in G.get(q,[])[:14]: print("    gate",f"T{t}{'pn'[ty[t]]}({x[t]},{y[t]}) {nm(int(a[t]))} - {nm(int(b[t]))}")
