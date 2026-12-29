"""m2diff.py : the extracted metal against the statistical metal map (met_llr.npy)
 -> out/m2split.json : extracted metal nets that fall apart when the pixels judged "no metal" are taken away (false bridges)
 -> out/m2miss.json  : metal seen by the second map where the extraction has none (lines lost), with the nets it touches"""
import numpy as np, cv2, json, collections
R = np.load("met_llr.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); H, W = min(R.shape[0], gM.shape[0]), min(R.shape[1], gM.shape[1]); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
M = np.asarray(gM[:H, :W]); r = np.asarray(R[:H, :W]); k3 = cv2.getStructuringElement(cv2.MORPH_CROSS, (3, 3))
# a) splits
good = ((M > 0) & (r > -2)).astype(np.uint8); good = cv2.medianBlur(good, 3) & (M > 0).astype(np.uint8)
n, lb, st, _ = cv2.connectedComponentsWithStats(good, connectivity=4, ltype=cv2.CV_32S); big = np.nonzero(st[:, 4] >= 60)[0]; big = big[big > 0]
own = {}; 
for v in big.tolist():
    a, b, w, h, ar = (int(q) for q in st[v]); q = M[b:b + h, a:a + w][lb[b:b + h, a:a + w] == v]; own[v] = int(np.bincount(q[:4000]).argmax())
by = collections.defaultdict(list)
for v, c in own.items(): by[c].append(v)
print("parts", len(big), "metal components with >= 2 parts", sum(len(v) > 1 for v in by.values()))
# adjacency of the parts through the rejected pixels of the same component
rest = ((M > 0) & ~np.isin(lb, big)).astype(np.uint8); nr, lr, sr, _ = cv2.connectedComponentsWithStats(rest, connectivity=8, ltype=cv2.CV_32S); pairs = collections.defaultdict(collections.Counter); isb = np.zeros(n, bool); isb[big] = True
for dy, dx in ((0, 1), (1, 0)):
    A, B = lr[:H - dy, :W - dx], lb[dy:, dx:]; C, D = lb[:H - dy, :W - dx], lr[dy:, dx:]; s = M[:H - dy, :W - dx] == M[dy:, dx:]
    for L_, O_ in ((A, B), (D, C)):
        k = (L_ > 0) & isb[O_] & s; u, c = np.unique(L_[k].astype(np.int64) * 10 ** 7 + O_[k], return_counts=True)
        for v, z in zip(u.tolist(), c.tolist()): pairs[v // 10 ** 7][v % 10 ** 7] += z
par = {v: v for v in big.tolist()}
def find(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
from scipy.spatial import cKDTree
E = []
for k, v in pairs.items():
    if len(v) < 2: continue
    a, b, w, h, ar = (int(q) for q in sr[k]); X0, Y0, X1, Y1 = max(0, a - 2), max(0, b - 2), min(W, a + w + 2), min(H, b + h + 2); loc = lb[Y0:Y1, X0:X1]; P = {}
    for q in v:
        ys, xs = np.nonzero(loc == q); s = slice(None, None, max(1, len(xs) // 3000)); P[q] = np.c_[xs[s] + X0, ys[s] + Y0].astype(np.float32)
    qs = list(P)
    for i in range(len(qs)):
        t = cKDTree(P[qs[i]])
        for j in range(i + 1, len(qs)): d, ix = t.query(P[qs[j]]); m = int(d.argmin()); E.append((float(d[m]), qs[i], qs[j], ((P[qs[j]][m] + P[qs[i]][ix[m]]) / 2).round(1).tolist(), k))
E.sort(key=lambda e: e[0]); out = []; mst = collections.defaultdict(list)
# what hangs on every part: gates and accepted metal - diffusion links
import pickle
D = pickle.load(open("egraph.pkl", "rb")); EE, rem = np.asarray(D["E"]), np.asarray(D["removed"]); att = collections.defaultdict(list); NLT = json.load(open("chip_netlist.json"))["transistors"]; hang = [(t["x"], t["y"], "g") for t in NLT if t["g"] is not None]
key = D["key"]; hang += [(EE[i, 3], EE[i, 4], "c") for i in np.nonzero(~rem & np.isin(EE[:, 2], (0, 8, 9)))[0]]
def part_at(x, y):
    x, y = int(round(x)), int(round(y))
    for r0 in (1, 3, 6):
        q = lb[max(0, y - r0):y + r0 + 1, max(0, x - r0):x + r0 + 1].ravel(); q = q[isb[q]]
        if len(q): return int(np.bincount(q).argmax())
    return None
seen_ = set()
for x, y, k in hang:
    if (round(x), round(y), k) in seen_: continue
    seen_.add((round(x), round(y), k)); v = part_at(x, y)
    if v: att[v].append((round(float(x)), round(float(y)), k))
for d, a, b, p, k in E:
    if find(a) == find(b): continue
    if d >= 3.5: out.append(dict(x=p[0], y=p[1], gap=round(d, 1), area=[int(st[a, 4]), int(st[b, 4])], box=[int(q) for q in sr[k][:4]], net=gid.get(own[a]), comp=own[a], parts=[int(a), int(b)], only=[True]))
    par[find(a)] = find(b); mst[a].append(b); mst[b].append(a)
def side(a, b):
    """attachments on the side of part a when the tie a - b is cut"""
    st_, seen = [a], {a}; r_ = []
    while st_:
        u = st_.pop(); r_ += att.get(u, [])
        for v in mst[u]:
            if v in seen or (u == a and v == b): continue
            seen.add(v); st_.append(v)
    return r_
for o in out: A_, B_ = side(*o["parts"]), side(*o["parts"][::-1]); o["hang"] = [len(A_), len(B_)]; o["ex"] = [A_[:3], B_[:3]]
rel = [o for o in out if min(o["hang"]) > 0]; print("splits with something on both sides:", len(rel), collections.Counter(min(20, int(o["gap"])) for o in rel)); json.dump(rel, open("../out/m2rel.json", "w"))
print("splits (gap >= 3.5 px):", len(out), collections.Counter(min(20, int(o["gap"])) for o in out)); json.dump(out, open("../out/m2split.json", "w")); np.save("../out/m2parts.npy", lb)
# b) lost metal
mis = ((M <= 0) & (r > 3)).astype(np.uint8); mis = cv2.morphologyEx(mis, cv2.MORPH_OPEN, np.ones((4, 4), np.uint8)); nm_, lm, sm, _ = cv2.connectedComponentsWithStats(mis, connectivity=8, ltype=cv2.CV_32S); o2 = []
for v in np.nonzero(sm[:, 4] >= 45)[0]:
    if v == 0: continue
    a, b, w, h, ar = (int(q) for q in sm[v]); X0, Y0, X1, Y1 = max(0, a - 4), max(0, b - 4), min(W, a + w + 4), min(H, b + h + 4); k = (lm[Y0:Y1, X0:X1] == v).astype(np.uint8); d = cv2.dilate(k, np.ones((7, 7), np.uint8)) > 0; q = M[Y0:Y1, X0:X1][d]; q = q[q > 0]; u, c = np.unique(q, return_counts=True); ys, xs = np.nonzero(k)
    dt = float(cv2.distanceTransform(np.pad(k, 1), cv2.DIST_L2, 3).max() * 2)
    o2.append(dict(x=round(float(xs.mean() + X0), 1), y=round(float(ys.mean() + Y0), 1), box=[a, b, w, h], px=ar, th=round(dt, 1), nets=sorted({gid.get(int(z), -int(z)) for z, e in zip(u, c) if e >= 4}), only=[True], comp=-1))
print("lost metal areas:", len(o2), "between two nets", sum(len(o["nets"]) >= 2 for o in o2), "touching none", sum(len(o["nets"]) == 0 for o in o2)); json.dump(o2, open("../out/m2miss.json", "w"))
print(sorted([(o["px"], o["x"], o["y"], o["box"][2:], o["th"], o["nets"][:5]) for o in o2], reverse=True)[:25])
