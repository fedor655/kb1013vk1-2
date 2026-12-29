"""pedges.py <tools> <work> L x y | tile:L:label : one piece, its bbox and all its direct edges (with the neighbour's bbox)"""
import sys, os, json
import numpy as np
sys.path.insert(0, sys.argv[1])
from egraph import load, find_node, KINDS
work = sys.argv[2]
D = load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
kidx = {k: i for i, k in enumerate(D["key"])}
if ":" in sys.argv[3]:
    tid, L, lb = sys.argv[3].split(":"); nd = kidx[(tid, L, int(lb))]
else:
    nd = find_node(D, work, sys.argv[3], float(sys.argv[4]), float(sys.argv[5]))
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
cache = {}
def bbox(k):
    if not isinstance(k, tuple) or k[0] not in tiles: return None
    tid, lay, lab = k
    if (tid, lay) not in cache:
        z = np.load(os.path.join(work, "tiles", tid, "sub.npz")); cache[(tid, lay)] = z["smreg"] if lay == "M" else z["sreg"]
    a = cache[(tid, lay)]; ys, xs = np.nonzero(a == lab)
    if not len(ys): return None
    t = tiles[tid]; return (int(xs.min() + t["ox"]), int(ys.min() + t["oy"]), int(xs.max() + t["ox"]), int(ys.max() + t["oy"]), len(ys))
print("piece", D["key"][nd], bbox(D["key"][nd]), "net", gid.get(int(comp[nd])))
for i, (u, v, k, x, y) in enumerate(D["E"]):
    u, v = int(u), int(v)
    if nd in (u, v):
        o = v if u == nd else u
        print(f"  {KINDS[int(k)]:8s} ({x:.0f},{y:.0f}) {'REMOVED ' if D['removed'][i] else ''}-> {D['key'][o]} {bbox(D['key'][o])}")
for t in D["TR"]:
    for j, nm in ((4, "g"), (5, "s"), (6, "d")):
        if t[j] == nd: print(f"  terminal {nm} of {t[2]} at ({t[0]:.1f},{t[1]:.1f})")
