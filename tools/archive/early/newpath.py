"""newpath.py <work> <old.json> A B : the current build joined old nets A and B. Shortest path (fewest
edges) in the current graph from a piece carrying an old-A terminal to one carrying an old-B terminal;
prints every edge on it (kind, place, ends), conditional kinds (cap, pad) marked with *."""
import sys, os, json
from collections import deque, defaultdict
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work, oldp, A, B = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
old = json.load(open(oldp))
D = egraph.load(work); E = D["E"]; rem = D["removed"]; key = D["key"]
kk = lambda x, y, t: (round(x), round(y), t)
om = {kk(t["x"], t["y"], t["type"]): t for t in old["transistors"]}
src, dst = set(), set()
for t in D["TR"]:
    o = om.get(kk(t[0], t[1], t[2]))
    if o is None: continue
    for k, i in (("g", 4), ("s", 5), ("d", 6)):
        if t[i] < 0: continue
        if o[k] == A: src.add(int(t[i]))
        elif o[k] == B: dst.add(int(t[i]))
adj = defaultdict(list)
for i in range(len(E)):
    if rem[i]: continue
    u, v = int(E[i, 0]), int(E[i, 1]); adj[u].append((v, i)); adj[v].append((u, i))
prev = {n: None for n in src}; q = deque(src); hit = None
while q:
    n = q.popleft()
    if n in dst: hit = n; break
    for m, i in adj[n]:
        if m not in prev: prev[m] = (n, i); q.append(m)
if hit is None: print("not joined"); sys.exit()
path = []
n = hit
while prev[n] is not None:
    p, i = prev[n]; path.append(i); n = p
for i in reversed(path):
    k = egraph.KINDS[int(E[i, 2])]
    print(f"{'*' if k in ('cap', 'pad') else ' '} {k:8s} ({E[i, 3]:.0f},{E[i, 4]:.0f})  {key[int(E[i, 0])]} - {key[int(E[i, 1])]}")
