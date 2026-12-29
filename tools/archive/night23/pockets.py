"""pockets.py : extracted diffusion pieces that lie in the open field of the p-well (closed bright area that is mostly violet), with links or terminals -> out/pockets.json"""
import numpy as np, json, pickle, collections, cv2
lo = np.load("strips.npy", mmap_mode="r"); i = np.load("strips_info.npz"); st, A, B, L = i["st"], i["A"], i["B"], i["L"]; n = len(A)
gp = np.load("gpieceD.npy", mmap_mode="r"); nm = np.load("full/nm.npy", mmap_mode="r"); H, W = min(lo.shape[0], gp.shape[0]), min(lo.shape[1], gp.shape[1])
import os
if not os.path.exists("strips_viol.npy"):
    v = np.zeros(n, np.int64); r = np.zeros(n, np.int64); g = np.zeros(n, np.int64)
    for y in range(0, H, 512):
        q = cv2.cvtColor(np.ascontiguousarray(nm[y:y + 512]), cv2.COLOR_BGR2LAB); s = np.asarray(lo[y:y + 512, :W]).ravel(); q = q[:, :W]; a = q[..., 1].ravel(); b = q[..., 2].ravel()
        v += np.bincount(s[a >= 128], minlength=n); r += np.bincount(s[(a <= 122)], minlength=n)
    np.save("strips_viol.npy", np.stack([v, r]))
v, r = np.load("strips_viol.npy"); ar = np.maximum(1, st[:, 4]); fv = v / ar
big = (st[:, 4] > 300); print("violet share of areas > 300 px, A in 121..131:", np.histogram(fv[big & (A > 121) & (A < 131)], bins=np.arange(0, 1.05, .1))[0])
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
C = np.load("egraph_comp.npy"); gid = {int(k): x for k, x in json.load(open("egraph_gid.json")).items()}; kid = {k: j for j, k in enumerate(key)}
adj = collections.defaultdict(list)
for j in np.nonzero(~rem)[0]: adj[int(E[j, 0])].append(j); adj[int(E[j, 1])].append(j)
term = collections.defaultdict(list)
for t in D["TR"]:
    for q in (5, 6):
        if t[q] >= 0: term[t[q]].append((t[2], round(t[0], 1), round(t[1], 1), "sd"[q - 5]))
tiles = json.load(open("tiles/tiles.json"))["tiles"]
# area of each piece
tot = collections.Counter(); inpk = collections.Counter(); first = {}; pocket = (st[:, 4] > 1000) & (fv > .3); pocket[0] = False; print("pockets", int(pocket.sum()))
P = [0]
for y in range(0, H, 512):
    p = np.asarray(gp[y:min(H, y + 512), :W]).ravel().astype(np.int64); s = np.asarray(lo[y:min(H, y + 512), :W]).ravel(); m = (p > 0) & (s > 0)
    u, c = np.unique(p[m], return_counts=True)
    for a, b in zip(u.tolist(), c.tolist()): tot[a] += b
    m2 = m & pocket[s]; u, f, c = np.unique(p[m2], return_index=True, return_counts=True); idx = np.nonzero(m2)[0]
    for a, k, b in zip(u.tolist(), f.tolist(), c.tolist()):
        inpk[a] += b
        if a not in first: first[a] = (int(idx[k] % W), int(idx[k] // W + y), int(s[idx[k]]))
out = []
for a, b in inpk.items():
    if b < .6 * tot[a] or b < 12: continue
    k = (tiles[a // 100000]["id"], "D", a % 100000); j = kid.get(k)
    if j is None: continue
    if not adj[j] and not term[j]: continue
    x, y, s = first[a]; y0, y1, x0, x1 = max(0, y - 70), min(H, y + 200), max(0, x - 150), min(W, x + 200); q = np.asarray(gp[y0:y1, x0:x1]) == a; ys, xs = np.nonzero(q)
    c = cv2.cvtColor(np.ascontiguousarray(nm[y0:y1, x0:x1]), cv2.COLOR_BGR2LAB)[q]; md = np.median(c, 0).astype(int).tolist(); mm = len(xs) // 2
    out.append(dict(key=list(k), x=float(xs[mm] + x0), y=float(ys[mm] + y0), px=int(tot[a]), box=[int(xs.min() + x0), int(ys.min() + y0), int(xs.max() + x0), int(ys.max() + y0)], area=int(st[s, 4]), viol=round(float(fv[s]), 2), lab=md, net=gid.get(int(C[j])), links=[[KINDS[int(E[e, 2])], float(E[e, 3]), float(E[e, 4])] for e in adj[j]], term=term[j]))
json.dump(out, open("../out/pockets.json", "w")); print("pieces in pockets with links or terminals", len(out)); print("with links", sum(bool(o["links"]) for o in out), "with terminals", sum(bool(o["term"]) for o in out))
print(collections.Counter(l[0] for o in out for l in o["links"]))
