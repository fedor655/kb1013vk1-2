"""metal2.py : a second, statistical marking of the metal.  Every pixel is judged by its colour on the metal photo GIVEN what lies below it (colour on the no-metal photo, 20 clusters):
Gaussian "metal" against Gaussian "no metal", both learned from the present extraction away from its edges -> met_llr.npy (int8, log-likelihood ratio, > 0 = metal)"""
import numpy as np, cv2, time
t0 = time.time(); gm = np.load("gm.npy", mmap_mode="r"); nm = np.load("full/nm.npy", mmap_mode="r"); gM = np.load("gpieceM.npy", mmap_mode="r"); H, W = min(gm.shape[0], nm.shape[0], gM.shape[0]), min(gm.shape[1], nm.shape[1], gM.shape[1]); K = 20
def lab(a, y0, y1):
    p, q = max(0, y0 - 4), min(H, y1 + 4); c = cv2.cvtColor(cv2.GaussianBlur(np.ascontiguousarray(a[p:q, :W]), (3, 3), 0.7), cv2.COLOR_BGR2LAB); return c[y0 - p:y0 - p + y1 - y0]
rng = np.random.default_rng(1); XS, YS, LS = [], [], []; k5 = np.ones((5, 5), np.uint8)
for y in range(0, H, 256):
    y1 = min(H, y + 256); m = (np.asarray(gM[y:y1, :W]) > 0).astype(np.uint8); inn, out = cv2.erode(m, k5) > 0, cv2.dilate(m, k5) == 0; a, b = lab(gm, y, y1), lab(nm, y, y1)
    for s, c in ((inn, 1), (out, 0)):
        ys, xs = np.nonzero(s)
        if not len(ys): continue
        o = rng.integers(0, len(ys), min(len(ys), 22000)); XS.append(a[ys[o], xs[o]]); YS.append(b[ys[o], xs[o]]); LS.append(np.full(len(o), c, np.uint8))
X, Y, L = np.concatenate(XS).astype(np.float32), np.concatenate(YS).astype(np.float32), np.concatenate(LS); print("samples", len(L), int(L.sum()), round(time.time() - t0), "s")
o = rng.permutation(len(Y))[:200000]; _, _, cen = cv2.kmeans(Y[o], K, None, (3, 40, .5), 2, cv2.KMEANS_PP_CENTERS)
def clus(Y): return np.argmin(((Y[:, None, :] - cen[None]) ** 2).sum(2), 1)
cl = np.concatenate([clus(Y[i:i + 200000]) for i in range(0, len(Y), 200000)]); P = {}
for k in range(K):
    for c in (0, 1):
        v = X[(cl == k) & (L == c)]
        if len(v) < 200: v = X[L == c]
        for _ in range(3):                         # robust: the extraction has mistakes
            mu, cov = v.mean(0), np.cov(v.T) + np.eye(3) * 4; d = np.einsum("ij,jk,ik->i", v - mu, np.linalg.inv(cov), v - mu); v = v[d < 16]
        P[k, c] = (mu, np.linalg.inv(cov), np.log(np.linalg.det(cov)))
    print(k, cen[k].round().tolist(), "metal", P[k, 1][0].round().tolist(), "none", P[k, 0][0].round().tolist(), int(((cl == k) & (L == 1)).sum()), int(((cl == k) & (L == 0)).sum()))
out = np.lib.format.open_memmap("met_llr.npy", "w+", np.int8, (H, W))
for y in range(0, H, 64):
    y1 = min(H, y + 64); x = lab(gm, y, y1).reshape(-1, 3).astype(np.float32); c = np.concatenate([clus(v) for v in np.array_split(lab(nm, y, y1).reshape(-1, 3).astype(np.float32), 4)]); r = np.zeros(len(x), np.float32)
    for k in np.unique(c):
        m = c == k; v = x[m]; e = []
        for q in (0, 1): mu, ic, ld = P[k, q]; e.append(-.5 * (np.einsum("ij,jk,ik->i", v - mu, ic, v - mu) + ld))
        r[m] = e[1] - e[0]
    out[y:y1] = np.clip(r, -100, 100).reshape(y1 - y, W).astype(np.int8)
out.flush(); print("done", round(time.time() - t0), "s")
