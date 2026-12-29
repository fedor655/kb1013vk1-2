"""netext.py <work> NET [NET...] : pieces of a net (tile, layer, label) with global bboxes and areas,
largest first, plus the edges leaving... (all edges of the net's nodes, by kind)."""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; nets = [int(a) for a in sys.argv[2:]]
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
for net in nets:
    nodes = [i for i, k in enumerate(D["key"]) if gid.get(int(comp[i])) == net]
    by_tile = defaultdict(list)
    for i in nodes:
        k = D["key"][i]
        if isinstance(k, tuple) and len(k) == 3 and k[0] in tiles: by_tile[k[0]].append((k[1], int(k[2])))
        else: print("  node", k)
    rows = []
    for tid, ks in by_tile.items():
        t = tiles[tid]; z = np.load(os.path.join(work, "tiles", tid, "sub.npz"))
        c = t["core"]
        for L, lab in ks:
            a = z["smreg" if L == "M" else "sreg"]
            ys, xs = np.nonzero(a == lab)
            if not len(xs): continue
            gx, gy = xs + t["ox"], ys + t["oy"]
            inc = (gx >= c[0]) & (gx < c[2]) & (gy >= c[1]) & (gy < c[3])
            if not inc.any(): continue
            rows.append((int(inc.sum()), tid, L, lab, int(gx[inc].min()), int(gx[inc].max()), int(gy[inc].min()), int(gy[inc].max())))
    rows.sort(reverse=True)
    print(f"net {net}: {len(nodes)} nodes")
    for r in rows[:30]: print(f"  {r[2]} {r[1]}:{r[3]:<5d} area {r[0]:6d}  x {r[4]}-{r[5]}  y {r[6]}-{r[7]}")
