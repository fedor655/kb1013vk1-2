"""mgap.py [Lmin=160 Bmin=138 gap=6] : false metal bridges, second method.  Sure metal = bright and yellow; two sure parts of one extracted metal piece whose nearest distance is >= gap px
(a step line across a real metal line is only 2-4 px) and that hang together only through the unsure pixels between them -> out/mgap.json"""
import numpy as np, cv2, json, collections, sys, pickle
LM, BM, GAP = (float(v) for v in (sys.argv[1:4] if len(sys.argv) > 3 else (160, 138, 6)))
gm = np.load("gm.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); H, W = gM.shape
b = np.zeros((H, W), np.uint8); w = np.zeros((H, W), np.uint8)
for y in range(0, H, 512):
    a, e = max(0, y - 4), min(H, y + 516); q = cv2.cvtColor(cv2.GaussianBlur(np.ascontiguousarray(gm[a:e]), (3, 3), 0.6), cv2.COLOR_BGR2LAB); s = slice(y - a, y - a + min(512, H - y)); mm = np.asarray(gM[y:y + 512]) > 0
    k = mm & (q[s][..., 2] >= BM) & (q[s][..., 0] >= LM); b[y:y + 512] = k; w[y:y + 512] = mm & ~k
nb, lb, sb, _ = cv2.connectedComponentsWithStats(b, connectivity=8, ltype=cv2.CV_32S); small = sb[:, 4] < 30; w |= (small[lb] & (lb > 0)).astype(np.uint8); lb[small[lb]] = 0
nw, lw, sw, _ = cv2.connectedComponentsWithStats(w, connectivity=8, ltype=cv2.CV_32S); del w, b
# parts touching a weak area
pairs = collections.defaultdict(collections.Counter)
for dy, dx in ((0, 1), (1, 0), (1, 1), (1, -1)):
    for y in range(0, H - dy, 1024):
        y1 = min(H - dy, y + 1024); xs0, xs1 = (0, W - dx) if dx >= 0 else (1, W)
        A, B = lw[y:y1, xs0:xs1], lb[y + dy:y1 + dy, xs0 + dx:xs1 + dx]; C, D = lb[y:y1, xs0:xs1], lw[y + dy:y1 + dy, xs0 + dx:xs1 + dx]; ga, gb = np.asarray(gM[y:y1, xs0:xs1]), np.asarray(gM[y + dy:y1 + dy, xs0 + dx:xs1 + dx]); same = ga == gb
        for L_, O_ in ((A, B), (D, C)):
            k = (L_ > 0) & (O_ > 0) & same
            c, n = np.unique(L_[k].astype(np.int64) * 10 ** 7 + O_[k], return_counts=True)
            for v, z in zip(c.tolist(), n.tolist()): pairs[v // 10 ** 7][v % 10 ** 7] += z
cand = {k: list(v) for k, v in pairs.items() if len(v) >= 2}; print("sure parts", int((sb[:, 4] >= 30).sum()), "weak areas", nw, "with two parts", len(cand))
# distances between the parts around each weak area; short gaps are real metal (step lines): union
par = {}
def find(x):
    par.setdefault(x, x)
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
far = []
for k, p in cand.items():
    x, y, ww, hh, n = (int(q) for q in sw[k])
    if ww > 400 and hh > 400: pass
    m = int(GAP) + 6; X0, Y0, X1, Y1 = max(0, x - 2), max(0, y - 2), min(W, x + ww + 2), min(H, y + hh + 2); loc = lb[Y0:Y1, X0:X1]; g = np.asarray(gM[Y0:Y1, X0:X1])
    pts = {}
    for q in p:
        ys, xs = np.nonzero(loc == q)
        if len(xs) > 4000: o = np.random.default_rng(0).permutation(len(xs))[:4000]; ys, xs = ys[o], xs[o]
        pts[q] = np.c_[xs, ys].astype(np.float32)
    from scipy.spatial import cKDTree
    tr = {q: cKDTree(v) for q, v in pts.items() if len(v)}; qs = list(tr); e = []
    for i in range(len(qs)):
        for j in range(i + 1, len(qs)): d = tr[qs[i]].query(pts[qs[j]])[0].min(); e.append((float(d), qs[i], qs[j]))
    e.sort()
    for d, a, c in e:
        if d < GAP: par[find(a)] = find(c)
        else: far.append((d, a, c, k))
far.sort(); out = []; tie = collections.Counter()
for d, a, c, k in far:
    if find(a) == find(c): continue
    x, y, ww, hh, n = (int(q) for q in sw[k]); out.append(dict(box=[x, y, ww, hh], px=n, gap=round(d, 1), parts=[int(a), int(c)], area=[int(sb[a, 4]), int(sb[c, 4])], only=[True], comp=int(np.bincount(np.asarray(gM[y:y + hh, x:x + ww])[lw[y:y + hh, x:x + ww] == k]).argmax())))
    par[find(a)] = find(c)
print("gaps >=", GAP, ":", len(out)); json.dump(out, open("../out/mgap.json", "w")); np.save("../out/mparts.npy", lb)
print(collections.Counter(min(20, int(o["gap"])) for o in out)); print([(o["box"][0] + o["box"][2] // 2, o["box"][1] + o["box"][3] // 2, o["gap"], o["area"]) for o in out[:20]])
