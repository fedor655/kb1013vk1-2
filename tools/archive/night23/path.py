"""path.py L x y  L x y : shortest chain of accepted links between two pieces (places of the links)"""
import sys, pickle, json, numpy as np, collections
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
C = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; id_ = {k: i for i, k in enumerate(key)}
tiles = json.load(open("tiles/tiles.json"))["tiles"]
def piece(L, x, y):
    x, y = int(float(x)), int(float(y))
    for t in tiles:
        c = t["core"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]:
            m = np.load(f"tiles/{t['id']}/sub.npz")["smreg" if L == "M" else "sreg"]; q = m[y - t["oy"] - 1:y - t["oy"] + 2, x - t["ox"] - 1:x - t["ox"] + 2].ravel(); q = q[q > 0]
            for v in np.unique(q):
                if (t["id"], L, int(v)) in id_: return id_[(t["id"], L, int(v))]
a = sys.argv[1:]; s, e = piece(*a[:3]), piece(*a[3:6]); adj = collections.defaultdict(list)
for i in np.nonzero(~rem)[0]: u, v = int(E[i, 0]), int(E[i, 1]); adj[u].append((v, i)); adj[v].append((u, i))
print("from", key[s], gid.get(int(C[s])), "to", key[e], gid.get(int(C[e]))); prev = {s: None}; Q = collections.deque([s])
while Q and e not in prev:
    u = Q.popleft()
    for v, i in adj[u]:
        if v not in prev: prev[v] = (u, i); Q.append(v)
if e not in prev: print("not connected")
else:
    p = []; u = e
    while prev[u]: v, i = prev[u]; p.append((KINDS[int(E[i, 2])], round(float(E[i, 3])), round(float(E[i, 4])), key[v], key[u])); u = v
    for q in p[::-1]: print("  ", *q)
