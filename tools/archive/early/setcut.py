"""setcut.py <work> NET "x0,y0,x1,y1[,type]" "x0,y0,x1,y1[,type]" : minimum edge cut inside one net between
the pieces holding the S/D terminals (of the given transistor type) inside box A and those inside box B.
Pieces are found from the transistor positions (nearest piece of the net within 14 px)."""
import sys, os, json
import numpy as np, networkx as nx
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work, net = sys.argv[1], int(sys.argv[2])
def box(s):
    v = s.split(","); return [float(x) for x in v[:4]], (v[4] if len(v) > 4 else None)
(ba, ta), (bb, tb) = box(sys.argv[3]), box(sys.argv[4])
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
nodes = [i for i in range(len(D["key"])) if gid.get(int(comp[i])) == net]
kid = {D["key"][i]: i for i in nodes}
# piece label maps per tile for this net
sub = {}
def piece_at(tid, X, Y, r=14):
    tid = str(tid).split(":")[0]
    if tid not in tiles: return None
    t = tiles[tid]
    if tid not in sub: sub[tid] = np.load(os.path.join(work, "tiles", tid, "sub.npz"))
    z = sub[tid]; x, y = int(round(X - t["ox"])), int(round(Y - t["oy"]))
    best = None
    for L, arr in (("D", z["sreg"]),):
        a = arr[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]
        for lab in np.unique(a):
            if lab == 0: continue
            k = (tid, L, int(lab))
            if k not in kid: continue
            ys, xs = np.nonzero(a == lab)
            d = np.min(np.hypot(xs + max(0, x - r) - x, ys + max(0, y - r) - y))
            if best is None or d < best[0]: best = (d, kid[k])
    return best[1] if best else None
A, B = set(), set()
for t in nl["transistors"]:
    if net not in (t["s"], t["d"]): continue
    for (bx, ty, S_) in ((ba, ta, A), (bb, tb, B)):
        if bx[0] <= t["x"] < bx[2] and bx[1] <= t["y"] < bx[3] and (ty is None or t["type"] == ty):
            p = piece_at(t["tile"], t["x"], t["y"])
            if p is not None: S_.add(p)
A -= B
print(f"net {net}: {len(nodes)} pieces; terminals' pieces A {len(A)} B {len(B)}")
H = egraph.nx_graph(D, set(nodes))
G = nx.DiGraph()
for u, v, d in H.edges(data=True):
    c = len(d["edges"])
    for a, b in ((u, v), (v, u)):
        if G.has_edge(a, b): G[a][b]["capacity"] += c
        else: G.add_edge(a, b, capacity=c)
for a in A: G.add_edge("SRC", a, capacity=10 ** 9)
for b in B: G.add_edge(b, "SNK", capacity=10 ** 9)
val, (Sset, Tset) = nx.minimum_cut(G, "SRC", "SNK")
print("cut value", val)
cut = [(u, v) for u in Sset if u != "SRC" for v in H[u] if v in Tset] if True else []
for u, v in cut:
    for i in H[u][v]["edges"]:
        e = D["E"][i]
        print(f"  {egraph.KINDS[int(e[2])]:8s} ({e[3]:.0f},{e[4]:.0f}) {D['key'][u]} | {D['key'][v]}")
# what each side holds
def side(S_):
    s = set(x for x in S_ if x not in ("SRC", "SNK"))
    from collections import Counter
    c = Counter()
    for t in nl["transistors"]:
        for k in ("s", "d"):
            if t[k] == net:
                p = piece_at(t["tile"], t["x"], t["y"])
                if p in s: c[t["type"]] += 1
    return len(s), dict(c)
print("side A:", side(Sset), " side B:", side(Tset))
