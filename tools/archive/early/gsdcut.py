"""gsdcut.py <work> [NET] : for every transistor whose gate is on its own source/drain (optionally only on NET):
minimum edge cut between its gate metal piece and its S/D diffusion pieces inside the net; the cut edges
are tallied by kind and listed (the false links that put the gate on its own S/D)."""
import sys, os, json
from collections import Counter, defaultdict
import numpy as np, networkx as nx
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; only = int(sys.argv[2]) if len(sys.argv) > 2 else None
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
kid = {k: i for i, k in enumerate(D["key"])}
sub = {}
def pieces_near(tid, X, Y, L, r):
    t = tiles[tid]
    if tid not in sub: sub[tid] = np.load(os.path.join(work, "tiles", tid, "sub.npz"))
    a = sub[tid]["smreg" if L == "M" else "sreg"]; x, y = int(round(X - t["ox"])), int(round(Y - t["oy"]))
    w = a[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
    return [kid[(tid, L, int(l))] for l in np.unique(w) if l and (tid, L, int(l)) in kid]
graphs = {}
tally = Counter(); rows = []
for t in nl["transistors"]:
    if t["g"] is None or t["g"] not in (t["s"], t["d"]): continue
    if only is not None and t["g"] != only: continue
    tid = str(t["tile"]).split(":")[0]
    if tid not in tiles: continue
    net = t["g"]
    gm = [i for i in pieces_near(tid, t["x"], t["y"], "M", 1) if gid.get(int(comp[i])) == net]
    sd = [i for i in pieces_near(tid, t["x"], t["y"], "D", 9) if gid.get(int(comp[i])) == net]
    if not gm or not sd: rows.append((t["type"], t["x"], t["y"], "no pieces", len(gm), len(sd))); continue
    if net not in graphs:
        nodes = set(np.nonzero(comp == comp[gm[0]])[0].tolist())
        graphs[net] = egraph.nx_graph(D, nodes)
    H = graphs[net]
    G = nx.Graph(); G.add_edges_from((u, v, {"capacity": len(d["edges"])}) for u, v, d in H.edges(data=True))
    for g_ in gm: G.add_edge("SRC", g_, capacity=10 ** 9)
    for s_ in sd:
        if s_ in gm: continue
        G.add_edge(s_, "SNK", capacity=10 ** 9)
    if "SNK" not in G: rows.append((t["type"], t["x"], t["y"], "gate piece is S/D piece")); continue
    DG = G.to_directed()
    val, (A, B) = nx.minimum_cut(DG, "SRC", "SNK")
    cut = [(u, v) for u in A if u != "SRC" for v in H[u] if v in B] if val < 10 ** 8 else []
    desc = []
    for u, v in cut:
        for i in H[u][v]["edges"]:
            e = D["E"][i]; k = egraph.KINDS[int(e[2])]
            tally[k] += 1; desc.append(f"{k}({e[3]:.0f},{e[4]:.0f})")
    rows.append((t["type"], t["x"], t["y"], f"cut {val}", " ".join(desc[:6])))
print("cut edge kinds:", dict(tally))
for r in rows: print(*r)
