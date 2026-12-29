"""capview.py <work> x0 y0 x1 y1 K out.png : m photo | nm photo, extracted metal edges (labels mreg, green),
one-side cap bridges from capbridges_all.json (red = kept)"""
import sys, os, json
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1, K = map(int, sys.argv[2:7]); out = sys.argv[7]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
H, W = y1 - y0, x1 - x0
m = np.zeros((H, W, 3), np.uint8); nm = m.copy(); ML = np.zeros((H, W), np.int64)
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ax0 >= ax1 or ay0 >= ay1: continue
    ox, oy = t["ox"], t["oy"]
    sl = (slice(ay0 - oy, ay1 - oy), slice(ax0 - ox, ax1 - ox)); dl = (slice(ay0 - y0, ay1 - y0), slice(ax0 - x0, ax1 - x0))
    m[dl] = cv2.imread(os.path.join(work, "tiles", t["id"], "m.png"))[sl]
    nm[dl] = cv2.imread(os.path.join(work, "tiles", t["id"], "nm.png"))[sl]
    mr = np.load(os.path.join(work, "tiles", t["id"], "labels.npz"))["mreg"][sl].astype(np.int64)
    ML[dl] = np.where(mr > 0, mr + 100000 * hash(t["id"]) % 1000003, 0)
def up(a): return cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
edge = np.zeros((H, W), bool)
edge[:, 1:] |= ML[:, 1:] != ML[:, :-1]; edge[1:, :] |= ML[1:, :] != ML[:-1, :]
E = cv2.resize(edge.astype(np.uint8), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST).astype(bool)
A, B = up(m), up(nm)
A[E] = (0, 200, 0); B[E] = (0, 200, 0)
bl = json.load(open(os.path.join(work, "capbridges_all.json")))
for b in bl:
    if not b["incore"]: continue
    if b["gx1"] < x0 or b["gx0"] > x1 or b["gy1"] < y0 or b["gy0"] > y1: continue
    c = (0, 0, 255) if b["kept"] else (255, 0, 255)
    for I in (A, B):
        cv2.rectangle(I, ((b["gx0"] - x0) * K, (b["gy0"] - y0) * K), ((b["gx1"] - x0) * K - 1, (b["gy1"] - y0) * K - 1), c, 1)
gs = 20
for I in (A, B):
    for x in range((x0 // gs + 1) * gs, x1, gs):
        cv2.putText(I, str(x), ((x - x0) * K + 2, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 255, 0), 1)
    for y in range((y0 // gs + 1) * gs, y1, gs):
        cv2.putText(I, str(y), (2, (y - y0) * K - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 255, 0), 1)
cv2.imwrite(out, np.hstack([A, B])); print(out)
