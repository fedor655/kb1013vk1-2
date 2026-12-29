"""netrails.py <tools> <work> net [N] : metal pieces of a net ranked by n / p S/D terminals on
the diffusion pieces they contact (piece + direct neighbours), with bboxes"""
import sys, os, json
from collections import defaultdict
import numpy as np
sys.path.insert(0, sys.argv[1]); import egraph as eg
work, net = sys.argv[2], int(sys.argv[3]); N = int(sys.argv[4]) if len(sys.argv) > 4 else 15
D = eg.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
cid = next(c for c, n in gid.items() if n == net)
nodes = set(np.nonzero(comp == cid)[0].tolist())
w = eg.terminal_weights(D)
nb = defaultdict(set)
for i, (u, v, k, x, y) in enumerate(D["E"]):
    if D["removed"][i]: continue
    u, v = int(u), int(v)
    if u in nodes and v in nodes and u != v: nb[u].add(v); nb[v].add(u)
bb = {}
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
def bbox(n):
    k = D["key"][n]
    if not (isinstance(k, tuple) and len(k) == 3): return None
    tid, L, lb = k; t = tiles[tid]
    z = np.load(os.path.join(work, "tiles", tid, "sub.npz")); a = z["smreg"] if L == "M" else z["sreg"]
    ys, xs = np.nonzero(a == lb)
    return (int(xs.min() + t["ox"]), int(ys.min() + t["oy"]), int(xs.max() + t["ox"]), int(ys.max() + t["oy"]), len(xs))
M = [n for n in nodes if isinstance(D["key"][n], tuple) and len(D["key"][n]) == 3 and D["key"][n][1] == "M"]
sc = {n: [sum(w[m][j] for m in nb[n] | {n}) for j in range(3)] for n in M}
print(f"net {net}: {len(nodes)} pieces, {len(M)} metal")
cache = {}
for j, nm in ((0, "n"), (1, "p")):
    print(f"-- metal pieces by {nm} S/D on contacted diffusion:")
    for n in sorted(M, key=lambda n: -sc[n][j])[:N]:
        if n not in cache: cache[n] = bbox(n)
        print(f"  {D['key'][n]} n {sc[n][0]:3d} p {sc[n][1]:3d} g {sc[n][2]:3d}  bbox {cache[n]}")
