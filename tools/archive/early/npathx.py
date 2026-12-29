"""npathx.py <work> L x y L x y [x:y ...] : like npath.py, but edges at the listed points (within 3 px) are
treated as removed; prints up to 4 successive shortest chains, each time also removing the cheapest-looking
edge of the previous chain (the first non-stitch edge), so alternative joins show up."""
import sys, os
from collections import deque, defaultdict
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; a = sys.argv[2:8]
excl = [tuple(map(float, p.split(":"))) for p in sys.argv[8:]]
D = egraph.load(work); KINDS = egraph.KINDS; key = D["key"]
E = D["E"][~D["removed"]]
s = egraph.find_node(D, work, a[0], float(a[1]), float(a[2])); t = egraph.find_node(D, work, a[3], float(a[4]), float(a[5]))
print("from", key[s], "to", key[t])
TR = D["TR"]; term = defaultdict(lambda: defaultdict(int))
for tr in TR:
    if tr[4] >= 0: term[int(tr[4])]["g" + tr[2]] += 1
    for k in (5, 6):
        if tr[k] >= 0: term[int(tr[k])]["sd" + tr[2]] += 1
def run(excl):
    adj = defaultdict(list)
    for i, (u, v, kd, x, y) in enumerate(E):
        if any(abs(x - ex) <= 3 and abs(y - ey) <= 3 for ex, ey in excl): continue
        u, v = int(u), int(v); adj[u].append((v, i)); adj[v].append((u, i))
    prev = {s: None}; dq = deque([s])
    while dq:
        n = dq.popleft()
        if n == t: break
        for m, i in adj[n]:
            if m not in prev: prev[m] = (n, i); dq.append(m)
    if t not in prev: return None
    path = []; n = t
    while prev[n] is not None: p, i = prev[n]; path.append((p, n, i)); n = p
    return path[::-1]
for k in range(4):
    path = run(excl)
    if path is None: print(f"chain {k}: none -- separated"); break
    print(f"chain {k}: {len(path)} hops")
    first = None
    for p, n, i in path:
        u, v, kd, x, y = E[i]
        kn = KINDS[int(kd)]
        print(f"   --{kn} ({x:.0f},{y:.0f})--> {key[n]} {dict(term[n])}")
        if first is None and kn not in ("stitch",): first = (float(x), float(y))
    excl.append(first)
