"""netsplit.py <work> NET x:y [x:y ...] : split a net by removing the egraph edges at the given points (within
3 px); prints each resulting part with its gate / source-drain terminal counts, bbox and sample transistors."""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np, networkx as nx
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work, net = sys.argv[1], int(sys.argv[2])
excl = [tuple(map(float, p.split(":"))) for p in sys.argv[3:]]
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
innet = np.array([gid.get(int(c)) == net for c in comp])
key = D["key"]; KINDS = egraph.KINDS
E = D["E"][~D["removed"]]
G = nx.Graph(); G.add_nodes_from(np.nonzero(innet)[0].tolist())
for u, v, kd, x, y in E:
    u, v = int(u), int(v)
    if not (innet[u] and innet[v]): continue
    if any(abs(x - ex) <= 3 and abs(y - ey) <= 3 for ex, ey in excl): continue
    G.add_edge(u, v)
term = defaultdict(list)
for tr in D["TR"]:
    if tr[4] >= 0 and innet[tr[4]]: term[int(tr[4])].append(("g", tr))
    for k in (5, 6):
        if tr[k] >= 0 and innet[tr[k]]: term[int(tr[k])].append(("sd", tr))
parts = sorted(nx.connected_components(G), key=len, reverse=True)
print(f"net {net}: {int(innet.sum())} pieces -> {len(parts)} parts")
for p in parts:
    ts = [x for n in p for x in term[n]]
    if not ts: continue
    c = Counter(f"{r}{tr[2]}" for r, tr in ts)
    xs = [tr[0] for r, tr in ts]; ys = [tr[1] for r, tr in ts]
    print(f"  part: {len(p)} pieces, terminals {dict(c)}, bbox ({min(xs):.0f},{min(ys):.0f})-({max(xs):.0f},{max(ys):.0f})")
    cl = defaultdict(Counter)
    for r, tr in ts: cl[(int(tr[0]) // 50 * 50, int(tr[1]) // 200 * 200)][f"{r}{tr[2]}"] += 1
    for (cx, cy), cc in sorted(cl.items()): print(f"      x {cx}..{cx+50} y {cy}..{cy+200}: {dict(cc)}")
