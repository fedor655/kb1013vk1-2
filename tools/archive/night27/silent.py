import sys, json, collections; sys.path.insert(0,".")
from nb2 import *
S_=json.load(open("silent.json")); W={}
for f in ("why_n4.txt",):
    for l in open(f): q=list(map(int,l.split())); W[q[0]]=q
def why(t):
    q=W.get(t); 
    return "?" if not q else "not in any island" if q[5] else "never conducts" if q[2]==0 else "matters for a level" if q[3] else "only holds a level" if q[4] else "a neighbour does the same"
blocks=NM["blocks"]
def block(t):
    for q in blocks:
        for r in q[2]:
            if r[0]<=x[t]<=r[2] and r[1]<=y[t]<=r[3]: return q[1]
    return "край"
G2=collections.defaultdict(list)
for t in S_:
    if 2440<x[t]<2462 and 5000<y[t]<6500: k="far end of the word lines"
    elif 2490<x[t]<2510 and 5000<y[t]<6500: k="edge of the program memory"
    elif t in (0,4647,5583,4967,4977,4997): k="separate test transistors"
    elif t in G.get(3028,[])+G.get(3029,[]) or 3028 in (a[t],b[t]): k="amplifier of the quartz"
    elif int(a[t]) in (2418,2421,3021,3022) or int(b[t]) in (2418,2421,3021,3022): k="pull-ups of input pads"
    else: k=why(t)
    G2[k].append(t)
for k,v in sorted(G2.items(),key=lambda q:-len(q[1])): print(k,len(v),dict(collections.Counter(block(t) for t in v).most_common(7)))
json.dump({k:v for k,v in G2.items()},open("silent_groups.json","w"))
v=G2["matters for a level"]; print(collections.Counter(nm(int(g[t])) for t in v).most_common(14)); print([(f"T{t}{'pn'[ty[t]]}",int(x[t]),int(y[t]),nm(int(g[t]))[:20],nm(W[t][6])[:26]) for t in v][:60])
