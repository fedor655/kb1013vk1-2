"""mneck.py : false metal bridges.  Extracted metal pixels whose colour is not metal (bluish / dark: B < BT) and that alone hold two bigger metal-coloured parts together -> out/mneck.json"""
import numpy as np, cv2, json, collections, sys
BT = int(sys.argv[1]) if len(sys.argv) > 1 else 127; LT = int(sys.argv[2]) if len(sys.argv) > 2 else 0; MINA = 40
gm = np.load("gm.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); H, W = gM.shape
m = np.zeros((H, W), np.uint8); b = np.zeros((H, W), np.uint8)
for y in range(0, H, 512):
    a, e = max(0, y - 4), min(H, y + 516); q = cv2.cvtColor(cv2.GaussianBlur(np.ascontiguousarray(gm[a:e]), (3, 3), 0.7), cv2.COLOR_BGR2LAB); s = slice(y - a, y - a + min(512, H - y))
    mm = np.asarray(gM[y:y + 512]) > 0; m[y:y + 512] = mm; b[y:y + 512] = mm & (q[s][..., 2] >= BT) & (q[s][..., 0] >= LT)
nb, lb, sb, cb = cv2.connectedComponentsWithStats(b, connectivity=4, ltype=cv2.CV_32S); w = (m > 0) & (b == 0)
nw, lw, sw, cw = cv2.connectedComponentsWithStats(w.astype(np.uint8), connectivity=8, ltype=cv2.CV_32S); print("bright parts", nb, "weak areas", nw)
small = sb[:, 4] < MINA
# small bright parts count as weak: merge them with the weak areas
w2 = w | (small[lb] & (lb > 0)); del w, lw
nw, lw, sw, cw = cv2.connectedComponentsWithStats(w2.astype(np.uint8), connectivity=8, ltype=cv2.CV_32S); print("weak areas with small parts", nw)
pairs = collections.defaultdict(collections.Counter)
for dy, dx in ((0, 1), (1, 0)):
    A, B = lw[:H - dy, :W - dx], lw[dy:, dx:]; P, Q = lb[:H - dy, :W - dx], lb[dy:, dx:]; gA, gB = gM[:H - dy, :W - dx], gM[dy:, dx:]
    for y in range(0, H - dy, 1024):
        s = slice(y, min(H - dy, y + 1024)); same = np.asarray(gA[s]) == np.asarray(gB[s])
        for L_, O_ in ((A[s], Q[s]), (B[s], P[s])):
            k = (L_ > 0) & (O_ > 0) & same; k &= ~small[O_]
            if k.any():
                c, n = np.unique(L_[k].astype(np.int64) * 10 ** 7 + O_[k], return_counts=True)
                for v, z in zip(c.tolist(), n.tolist()): pairs[v // 10 ** 7][v % 10 ** 7] += z
cand = {k: v for k, v in pairs.items() if len(v) >= 2}; print("weak areas between two parts", len(cand))
# graph of the parts: is the weak area the only tie?
adj = collections.defaultdict(list)
for k, v in cand.items():
    p = list(v)
    for q in p[1:]: adj[p[0]].append((q, k)); adj[q].append((p[0], k))
sys.setrecursionlimit(100000)
def reach(a, b_, ban):
    st, seen = [a], {a}
    while st:
        u = st.pop()
        if u == b_: return True
        for v, k in adj[u]:
            if k != ban and v not in seen: seen.add(v); st.append(v)
    return False
out = []
for k, v in cand.items():
    p = list(v); x, y, ww, hh, n = (int(q) for q in sw[k])
    alone = [not reach(p[0], q, k) for q in p[1:]]
    X0, Y0, X1, Y1 = max(0, x - 16), max(0, y - 16), min(W, x + ww + 16), min(H, y + hh + 16); loc = lb[Y0:Y1, X0:X1]; geo = []
    for q in p:
        ys, xs = np.nonzero(loc == q)
        # part near the weak area only
        d = np.hypot(np.maximum(0, np.maximum(x - X0 - xs, xs - (x + ww - 1 - X0))), np.maximum(0, np.maximum(y - Y0 - ys, ys - (y + hh - 1 - Y0)))); s = d <= 16; xs, ys = xs[s], ys[s]
        if len(xs) < 5: geo.append((0, 0, 0, 0)); continue
        geo.append((float(xs.mean() + X0), float(ys.mean() + Y0), float(xs.std() * 3.46), float(ys.std() * 3.46)))
    out.append(dict(id=int(k), box=[x, y, ww, hh], px=n, parts=[int(sb[q, 4]) for q in p], cont=[int(v[q]) for q in p], only=alone, geo=geo, comp=int(gM[tuple(np.argwhere(lw[y:y + hh, x:x + ww] == k)[0] + [y, x])])))
json.dump(out, open(f"../out/mneck_{BT}_{LT}.json", "w")); print("only ties", sum(any(o["only"]) for o in out))
