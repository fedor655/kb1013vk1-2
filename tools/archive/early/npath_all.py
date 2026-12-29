"""npath.py <work> L x y L x y : shortest chain (fewest edges, removed edges skipped) between the egraph
pieces under two points; every hop with edge kind / place and the piece's bbox, size and terminals"""
import sys, os, json
from collections import deque, defaultdict, Counter
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; a = sys.argv[2:]
D = egraph.load(work); KINDS = egraph.KINDS; key = D["key"]
E = D["E"]; REM = D["removed"]
s = egraph.find_node(D, work, a[0], float(a[1]), float(a[2])); t = egraph.find_node(D, work, a[3], float(a[4]), float(a[5]))
print("from", key[s], "to", key[t])
adj = defaultdict(list)
for j, (u, v, kd, x, y) in enumerate(E):
    u, v = int(u), int(v); adj[u].append((v, j)); adj[v].append((u, j))
term = defaultdict(Counter)
for tr in D["TR"]:
    term[tr[4]]["g" + tr[2]] += 1; term[tr[5]]["sd" + tr[2]] += 1; term[tr[6]]["sd" + tr[2]] += 1
tiles = {tt["id"]: tt for tt in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
subs = {}
def bbox(n):
    k = key[n]
    if not (isinstance(k, tuple) and len(k) == 3 and k[0] in tiles): return ""
    if k[0] not in subs: subs[k[0]] = np.load(os.path.join(work, "tiles", k[0], "sub.npz"))
    arr = subs[k[0]]["smreg" if k[1] == "M" else "sreg"]; tt = tiles[k[0]]
    ys, xs = np.nonzero(arr == int(k[2]))
    if not len(xs): return "empty"
    return f"bbox ({xs.min()+tt['ox']},{ys.min()+tt['oy']})-({xs.max()+tt['ox']},{ys.max()+tt['oy']}) n{len(xs)}"
prev = {s: None}; dq = deque([s])
while dq:
    u = dq.popleft()
    if u == t: break
    for v, j in adj[u]:
        if v not in prev: prev[v] = (u, j); dq.append(v)
if t not in prev: print("not connected"); sys.exit()
chain = []; u = t
while prev[u]: pu, j = prev[u]; chain.append((pu, u, j)); u = pu
print(f"  {key[s]} {bbox(s)} {dict(term[s])}")
for pu, u, j in reversed(chain):
    e = E[j]
    print(f"  --{'REMOVED ' if REM[j] else ''}{KINDS[int(e[2])]} ({e[3]:.0f},{e[4]:.0f})--> {key[u]} {bbox(u)} {dict(term[u])}")
