"""splitcut.py <work> net "A-selector" "B-selector" [maxprint]: a net of the current build carries two things that
should be apart.  Minimum edge cut (current egraph) between the pieces of the terminals picked by A and by B.
selector: comma list of  g|sd|psd|nsd  [ :x0:x1:y0:y1 ]   e.g. "psd" (p S/D anywhere), "g::::4470:4515"."""
import sys, os, json, pickle
import numpy as np, networkx as nx
work, net = sys.argv[1], int(sys.argv[2]); selA, selB = sys.argv[3], sys.argv[4]
NP = int(sys.argv[5]) if len(sys.argv) > 5 else 40
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad"]
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
key = lambda x, y, ty: (round(x), round(y), ty)
cur = {key(t["x"], t["y"], t["type"]): t for t in nl["transistors"]}
def parse(sel):
    out = []
    for s in sel.split(","):
        f = s.split(":"); kind = f[0]
        box = [float(v) if v else None for v in (f[1:] + [""] * 4)[:4]]
        out.append((kind, box))
    return out
def pick(sel, t, k):
    for kind, (x0, x1, y0, y1) in parse(sel):
        if kind == "g" and k != "g": continue
        if kind in ("sd", "psd", "nsd") and k == "g": continue
        if kind == "psd" and t[2] != "p": continue
        if kind == "nsd" and t[2] != "n": continue
        if x0 is not None and t[0] < x0: continue
        if x1 is not None and t[0] > x1: continue
        if y0 is not None and t[1] < y0: continue
        if y1 is not None and t[1] > y1: continue
        return True
    return False
src, snk = set(), set()
for t in D["TR"]:
    o = cur.get(key(t[0], t[1], t[2]))
    if o is None: continue
    for k, i in (("g", 4), ("s", 5), ("d", 6)):
        if t[i] < 0 or o[k] != net: continue
        if pick(selA, t, k): src.add(int(t[i]))
        if pick(selB, t, k): snk.add(int(t[i]))
both = src & snk; src -= both; snk -= both
cs = {int(comp[n]) for n in src}; ct = {int(comp[n]) for n in snk}
print(f"A: {len(src)} pieces in comps {sorted(cs)[:5]}; B: {len(snk)} pieces in comps {sorted(ct)[:5]}; on both {len(both)}")
for c in cs & ct:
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
    print(f"component {c}: {len(nodes)} pieces, cut value {val}, {len(cut)} piece pairs")
    rows = []
    for u, v in cut:
        for i in H[u][v]["edges"]:
            e = D["E"][i]
            rows.append((e[3], e[4], KINDS[int(e[2])], D["key"][u], D["key"][v]))
    for r in sorted(rows)[:NP]:
        print(f"  {r[2]:8s} ({r[0]:.0f},{r[1]:.0f})  {r[3]} - {r[4]}")
