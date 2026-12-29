"""lev.py : closed bright areas of the no-metal photo at three brightness levels with their properties
lev_<T>.npy (labels) and lev_<T>.npz (st, L, A, B, viol = share of A >= 128, olive = share of B >= 138, th = widest place)"""
import numpy as np, cv2, os, time
nm = np.load("full/nm.npy", mmap_mode="r"); H, W = nm.shape[:2]; t0 = time.time()
L, A, B = (np.empty((H, W), np.uint8) for _ in range(3))
for y in range(0, H, 512):
    q = cv2.cvtColor(np.ascontiguousarray(nm[y:y + 512]), cv2.COLOR_BGR2LAB); L[y:y + 512], A[y:y + 512], B[y:y + 512] = q[..., 0], q[..., 1], q[..., 2]
for T in (88, 104, 120):
    n, lab, st, _ = cv2.connectedComponentsWithStats((L >= T).astype(np.uint8), connectivity=4, ltype=cv2.CV_32S); ar = np.maximum(1, st[:, 4]).astype(np.float64)
    np.save(f"lev_{T}.npy", lab); s = [np.zeros(n) for _ in range(5)]; th = np.zeros(n, np.float32)
    for y in range(0, H, 512):
        y1 = min(H, y + 512); f = lab[y:y1].ravel()
        for k, X in enumerate((L, A, B)): s[k] += np.bincount(f, X[y:y1].ravel().astype(np.float32), n)
        s[3] += np.bincount(f[A[y:y1].ravel() >= 128], minlength=n); s[4] += np.bincount(f[B[y:y1].ravel() >= 138], minlength=n)
        a, b = max(0, y - 80), min(H, y1 + 80); d = cv2.distanceTransform((L[a:b] >= T).astype(np.uint8), cv2.DIST_L2, 3)[y - a:y - a + y1 - y].ravel()
        o = np.argsort(f, kind="stable"); g = f[o]; st_ = np.r_[0, np.nonzero(np.diff(g))[0] + 1]; m = np.maximum.reduceat(d[o], st_); th[g[st_]] = np.maximum(th[g[st_]], m)
    np.savez(f"lev_{T}.npz", st=st, L=s[0] / ar, A=s[1] / ar, B=s[2] / ar, viol=s[3] / ar, olive=s[4] / ar, th=th * 2); print(T, n, round(time.time() - t0), "s"); del lab
