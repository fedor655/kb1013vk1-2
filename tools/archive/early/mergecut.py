"""mergecut.py <work> old_netlist.json A B [maxprint] : the current build merged the old nets A and B.
Minimum edge cut (current egraph) between the pieces carrying terminals that were on A in the old
netlist and the pieces carrying terminals that were on B (transistors matched by position + type)."""
import sys, os, json, pickle
from collections import defaultdict
import numpy as np, networkx as nx
work, oldp, A, B = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
NP = int(sys.argv[5]) if len(sys.argv) > 5 else 40
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad"]
old = json.load(open(oldp))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
key = lambda x, y, ty: (round(x), round(y), ty)
om = {key(t["x"], t["y"], t["type"]): t for t in old["transistors"]}
src, snk = set(), set()
for t in D["TR"]:
    o = om.get(key(t[0], t[1], t[2]))
    if o is None: continue
    for k, i in (("g", 4), ("s", 5), ("d", 6)):
        if t[i] < 0: continue
        if o[k] == A: src.add(int(t[i]))
        elif o[k] == B: snk.add(int(t[i]))
both = src & snk
src -= both; snk -= both
cs = {int(comp[n]) for n in src}; ct = {int(comp[n]) for n in snk}
common = cs & ct
print(f"old {A}: {len(src)} pieces in {len(cs)} comps; old {B}: {len(snk)} pieces in {len(ct)} comps; "
      f"shared comps {len(common)}; pieces on both {len(both)}")
for c in common:
    nodes = set(np.nonzero(comp == c)[0].tolist())
    H = nx.Graph(); H.add_nodes_from(nodes)
    for i, (u, v, kd, x, y) in enumerate(D["E"]):
        if D["removed"][i]: continue
        u, v = int(u), int(v)
        if u in nodes and v in nodes and u != v:
            if H.has_edge(u, v): H[u][v]["capacity"] += 1; H[u][v]["edges"].append(i)
            else: H.add_edge(u, v, capacity=1, edges=[i])
    for n in src & nodes: H.add_edge("S", n, capacity=10 ** 9)
    for n in snk & nodes: H.add_edge(n, "T", capacity=10 ** 9)
    val, (S_, T_) = nx.minimum_cut(H, "S", "T")
    cut = [(u, v) for u in S_ for v in H[u] if v in T_ and u != "S" and v != "T"]
    print(f"component {c}: {len(nodes)} pieces, cut value {val}, {len(cut)} edges")
    rows = []
    for u, v in cut:
        for i in H[u][v]["edges"]:
            e = D["E"][i]
            rows.append((e[3], e[4], KINDS[int(e[2])], D["key"][u], D["key"][v]))
    for r in sorted(rows)[:NP]:
        print(f"  {r[2]:8s} ({r[0]:.0f},{r[1]:.0f})  {r[3]} - {r[4]}")
