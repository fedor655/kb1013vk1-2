"""strips.py [T=88] : second, independent marking of the diffusion strips on the no-metal photo.
A strip, a contact square, a gate window are bright areas closed by dark outlines; every closed bright area = one component.
Writes strips.npy (int32 labels), strips_info.npz (bbox, area, mean Lab)."""
import sys, numpy as np, cv2
opt = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); T = int(opt.get("T", 88))
nm = np.load("full/nm.npy", mmap_mode="r"); H, W = nm.shape[:2]
L = np.empty((H, W), np.uint8); A = np.empty((H, W), np.uint8); B = np.empty((H, W), np.uint8)
for y in range(0, H, 512):
    q = cv2.cvtColor(np.ascontiguousarray(nm[y:y + 512]), cv2.COLOR_BGR2LAB); L[y:y + 512], A[y:y + 512], B[y:y + 512] = q[..., 0], q[..., 1], q[..., 2]
free = (L >= T).astype(np.uint8)
n, lab, st, ce = cv2.connectedComponentsWithStats(free, connectivity=4, ltype=cv2.CV_32S)
print("components", n, "area>=20:", int((st[1:, 4] >= 20).sum()))
f = lab.ravel(); ar = np.maximum(1, st[:, 4]).astype(np.float64)
m = [np.bincount(f, X.ravel().astype(np.float32), n) / ar for X in (L, A, B)]
np.save("strips.npy", lab); np.savez("strips_info.npz", st=st, L=m[0], A=m[1], B=m[2])
o = np.argsort(-st[1:, 4])[:12] + 1
for i in o: print(i, st[i].tolist(), [round(float(q[i]), 1) for q in m])
