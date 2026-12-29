"""mtrace.py L x y [depth] : the piece at (x,y) of layer L and everything it is tied to, link by link (breadth first), with the places of the links"""
import sys, pickle, json, numpy as np, collections
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"])
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
C = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
L, x, y = sys.argv[1], int(float(sys.argv[2])), int(float(sys.argv[3])); depth = int(sys.argv[4]) if len(sys.argv) > 4 else 3
tiles = {t["id"]: t for t in json.load(open("tiles/tiles.json"))["tiles"]}; id_ = {k: i for i, k in enumerate(key)}; cache = {}
def piece(L, x, y):
    out = []
    for t in tiles.values():
        c = t["core"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]:
            z = np.load(f"tiles/{t['id']}/sub.npz"); m = z["smreg" if L == "M" else "sreg"]; q = m[y - t["oy"] - 1:y - t["oy"] + 2, x - t["ox"] - 1:x - t["ox"] + 2].ravel(); q = q[q > 0]
            for v in np.unique(q): out.append((t["id"], L, int(v)))
    return out
adj = collections.defaultdict(list)
for i in np.nonzero(~rem)[0]: u, v = int(E[i, 0]), int(E[i, 1]); adj[u].append((v, i)); adj[v].append((u, i))
def box(k):
    t = tiles[k[0]]; 
    if k[0] not in cache: z = np.load(f"tiles/{k[0]}/sub.npz"); cache[k[0]] = (z["smreg"], z["sreg"])
    m = cache[k[0]][0 if k[1] == "M" else 1]; ys, xs = np.nonzero(m == k[2]); return (int(xs.min()) + t["ox"], int(ys.min()) + t["oy"], int(xs.max()) + t["ox"], int(ys.max()) + t["oy"], len(xs)) if len(xs) else None
for k in piece(L, x, y):
    if k not in id_: print("no node", k); continue
    s = id_[k]; print("start", k, box(k), "net", gid.get(int(C[s]))); seen = {s}; Q = [(s, 0)]
    while Q:
        u, d = Q.pop(0)
        if d >= depth: continue
        for v, i in adj[u]:
            if v in seen: continue
            seen.add(v); print("  " * (d + 1), KINDS[int(E[i, 2])], (round(float(E[i, 3])), round(float(E[i, 4]))), key[u], "->", key[v], box(key[v])); Q.append((v, d + 1))
