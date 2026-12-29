"""epath.py <work> L,x,y L,x,y [box=x0,y0,x1,y1]: shortest egraph path between the pieces at two points
(pieces looked up in the tile whose core holds the point); edges optionally limited to a box."""
import sys, os, json, collections
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
import egraph
a = sys.argv[1:]; work = a[0]
opt = dict(v.split("=", 1) for v in a[1:] if "=" in v)
pts = [v for v in a[1:] if "=" not in v]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
r = egraph.load(work); key = r["key"]; E = r["E"]; rem = r["removed"]
idx = {k: i for i, k in enumerate(key)} if isinstance(key, list) else {v: k for k, v in key.items()}
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow"]
def node_at(L, x, y):
    for t in tiles:
        c = t["core"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]:
            z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
            arr = z["sreg"] if L == "D" else z["smreg"]
            v = int(arr[int(y) - t["oy"], int(x) - t["ox"]])
            k = (t["id"], L, v)
            return k, (idx.get(k) if isinstance(key, list) else idx.get(k))
    return None, None
ends = []
for p in pts:
    L, x, y = p.split(","); k, n = node_at(L, float(x), float(y)); print(p, "->", k, n); ends.append(n)
box = [float(v) for v in opt["box"].split(",")] if "box" in opt else None
drop = set()
for p in [q for q in opt.get("drop", "").split(";") if q]:
    L, x, y = p.split(","); drop.add(node_at(L, float(x), float(y))[1])
adj = collections.defaultdict(list)
for i, e in enumerate(E):
    u, v, kd, x, y = int(e[0]), int(e[1]), int(e[2]), float(e[3]), float(e[4])
    if rem[i] or u in drop or v in drop: continue
    if box and not (box[0] <= x <= box[2] and box[1] <= y <= box[3]): continue
    adj[u].append((v, kd, x, y)); adj[v].append((u, kd, x, y))
src, dst = ends
prev = {src: None}; dq = collections.deque([src])
while dq:
    u = dq.popleft()
    if u == dst: break
    for v, kd, x, y in adj[u]:
        if v not in prev: prev[v] = (u, kd, x, y); dq.append(v)
if dst not in prev: print("no path"); sys.exit()
path = []; u = dst
while prev[u] is not None:
    pu, kd, x, y = prev[u]; path.append((pu, u, KINDS[kd] if kd < len(KINDS) else kd, x, y)); u = pu
inv = key if isinstance(key, list) else {v: k for k, v in key.items()}
for pu, u, kd, x, y in reversed(path):
    print(f"  {inv[pu] if isinstance(key, list) else key[pu]} -{kd}@({x:.1f},{y:.1f})-> {key[u]}")
