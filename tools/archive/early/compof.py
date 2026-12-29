"""compof.py <tools> <work> L x y [maxlist] : all pieces of the component under a point, with bboxes and edges"""
import sys, os, json
import numpy as np
sys.path.insert(0, sys.argv[1])
from egraph import load, find_node, KINDS
work = sys.argv[2]
D = load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
if sys.argv[3].startswith("RAM:"):          # a RAM template net: compof.py <tools> <work> RAM:RL1.10 [maxlist]
    nd = D["key"].index(("RAM", sys.argv[3][4:])); N = int(sys.argv[4]) if len(sys.argv) > 4 else 60
else:
    L, x, y = sys.argv[3], float(sys.argv[4]), float(sys.argv[5])
    N = int(sys.argv[6]) if len(sys.argv) > 6 else 60
    nd = find_node(D, work, L, x, y)
print("node", nd, D["key"][nd])
nodes = set(np.nonzero(comp == comp[nd])[0].tolist())
print("component pieces:", len(nodes))
# bboxes from sub.npz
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
for n in sorted(nodes)[:N]:
    print("  ", D["key"][n], bbox(D["key"][n]))
E = D["E"]
cnt = 0
for i, (u, v, k, ex, ey) in enumerate(E):
    if D["removed"][i]: continue
    if int(u) in nodes or int(v) in nodes:
        cnt += 1
        if cnt <= N: print("   edge", KINDS[int(k)], f"({ex:.0f},{ey:.0f})", D["key"][int(u)], D["key"][int(v)])
print("edges:", cnt)
