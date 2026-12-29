"""tpieces.py <work> tile L x0 y0 x1 y1 zoom out id [id ...]: the given sub-pieces of one tile (L = D or M) coloured
over the no-metal (D) or metal (M) photo; prints their global bboxes and sizes."""
import sys, os, json
import numpy as np, cv2
a = sys.argv[1:]; work, tid, L = a[0], a[1], a[2]; x0, y0, x1, y1 = map(int, a[3:7]); Z = float(a[7]); out = a[8]
ids = [int(v) for v in a[9:]]
t = next(t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"] if t["id"] == tid)
z = np.load(os.path.join(work, "tiles", tid, "sub.npz")); arr = z["sreg"] if L == "D" else z["smreg"]
ox, oy = t["ox"], t["oy"]
src = np.load(os.path.join(work, "full", "nm.npy") if L == "D" else os.path.join(work, "gm.npy"), mmap_mode="r")
im = np.ascontiguousarray(src[y0:y1, x0:x1]).copy()
sub = arr[y0 - oy:y1 - oy, x0 - ox:x1 - ox]
cols = [(0, 0, 255), (0, 255, 255), (255, 0, 255), (0, 255, 0), (255, 128, 0), (0, 128, 255), (255, 255, 0), (128, 0, 255)]
ov = im.copy()
for i, pid in enumerate(ids):
    ys, xs = np.nonzero(arr == pid)
    print(L, pid, len(ys), "x", xs.min() + ox, xs.max() + ox, "y", ys.min() + oy, ys.max() + oy, "col", cols[i % len(cols)])
    ov[sub == pid] = cols[i % len(cols)]
im = cv2.addWeighted(im, 0.45, ov, 0.55, 0)
im = cv2.resize(im, None, fx=Z, fy=Z, interpolation=cv2.INTER_NEAREST)
for gx in range((x0 // 10 + 1) * 10, x1, 10):
    X = int((gx - x0) * Z); cv2.line(im, (X, 0), (X, 3 if gx % 50 else 9), (0, 0, 255), 1)
    if gx % 50 == 0: cv2.putText(im, str(gx), (X + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1)
for gy in range((y0 // 10 + 1) * 10, y1, 10):
    Y = int((gy - y0) * Z); cv2.line(im, (0, Y), (3 if gy % 50 else 9, Y), (0, 0, 255), 1)
    if gy % 50 == 0: cv2.putText(im, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1)
cv2.imwrite(out, im); print(out, im.shape)
