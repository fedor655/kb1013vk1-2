"""closedT.py : a diffusion strip is a bright area closed by the dark oxide step.  For every extracted diffusion piece: the lowest threshold T at which it lies (>= share) in a
closed area that is not the violet field.  Pieces that are never closed are reflections (halos), not conductors.  -> closedT.pkl {(tile,"D",id): (T or 0, share, area px, violet share, piece px)}"""
import json, numpy as np, cv2, sys, pickle, time
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import egraph
TS = (88, 96, 104, 112, 120, 128, 136); nm = np.load("full/nm.npy", mmap_mode="r"); H, W = nm.shape[:2]; out = {}; t0 = time.time()
for t in json.load(open("tiles/tiles.json"))["tiles"]:
    z = egraph.load_sub(".", t["id"]); P = z["sreg"]; ox, oy = t["ox"], t["oy"]; h, w = min(P.shape[0], H - oy), min(P.shape[1], W - ox); P = P[:h, :w]; P = np.where(z["dsub"][P] >= 0, P, 0)
    q = cv2.cvtColor(np.ascontiguousarray(nm[oy:oy + h, ox:ox + w]), cv2.COLOR_BGR2LAB); L, A = q[..., 0], q[..., 1]; K = int(P.max()) + 1; m = P > 0; pm = P[m].astype(np.int64)
    px = np.bincount(pm, minlength=K); res = {}
    viol = A >= 128; olive = q[..., 2] >= 138
    for T in TS:
        n, lab, st, _ = cv2.connectedComponentsWithStats((L >= T).astype(np.uint8), connectivity=4, ltype=cv2.CV_32S); ar = np.maximum(1, st[:, 4]); fv = np.bincount(lab[viol], minlength=n) / ar
        fo = np.bincount(lab[olive], minlength=n) / ar
        ma = np.bincount(lab.ravel(), weights=A.ravel().astype(np.float64), minlength=n) / ar
        dt = cv2.distanceTransform((L >= T).astype(np.uint8), cv2.DIST_L2, 3); th = np.zeros(n, np.float32); np.maximum.at(th, lab.ravel(), dt.ravel()); th = th * 2
        code = pm * n + lab[m]; u, c = np.unique(code, return_counts=True); p, l = u // n, u % n; ok = l > 0; p, l, c = p[ok], l[ok], c[ok]
        o = np.lexsort((-c, p)); p, l, c = p[o], l[o], c[o]; f = np.r_[True, p[1:] != p[:-1]] if len(p) else np.zeros(0, bool)
        for a, b, d in zip(p[f].tolist(), l[f].tolist(), c[f].tolist()):
            if a in res: continue
            s = d / px[a]
            if s >= .5 and (fv[b] < .15 or th[b] <= 15.5 or fo[b] > .2): res[a] = (T, round(s, 2), int(ar[b]), round(float(fv[b]), 2), int(px[a]), round(float(ma[b]), 1), round(float(fo[b]), 2), round(float(th[b]), 1))
    for a in np.nonzero(px)[0].tolist(): out[(t["id"], "D", a)] = res.get(a, (0, 0, 0, 0, int(px[a]), 0, 0, 0))
pickle.dump(out, open("closedT.pkl", "wb")); v = np.array([r[0] for r in out.values()]); print(len(out), {int(k): int((v == k).sum()) for k in np.unique(v)}, round(time.time() - t0), "s")
