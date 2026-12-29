"""owgal.py work bakdir out.png [N] [seed] : gallery of diffusion added since the backup (labels.npz reg), random sample"""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
work, bak, outp = sys.argv[1:4]
N = int(sys.argv[4]) if len(sys.argv) > 4 else 36; seed = int(sys.argv[5]) if len(sys.argv) > 5 else 0
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
items = []
for t in tiles:
    p_new = os.path.join(work, "tiles", t["id"], "labels.npz"); p_old = os.path.join(bak, t["id"], "labels.npz")
    if not (os.path.exists(p_new) and os.path.exists(p_old)): continue
    a = np.load(p_old)["reg"] > 0; b = np.load(p_new)["reg"] > 0
    c = t["core"]; x0, y0, x1, y1 = c[0] - t["ox"], c[1] - t["oy"], c[2] - t["ox"], c[3] - t["oy"]
    add = np.zeros_like(a); add[y0:y1, x0:x1] = (b & ~a)[y0:y1, x0:x1]
    lab, n = ndi.label(add, np.ones((3, 3)))
    for i, sl in enumerate(ndi.find_objects(lab), start=1):
        ar = int((lab[sl] == i).sum())
        if ar < 40: continue
        items.append((t["id"], sl[1].start, sl[0].start, sl[1].stop, sl[0].stop, ar))
print("added components >= 40 px:", len(items), " total px", sum(i[5] for i in items))
rng = np.random.default_rng(seed)
pick = [items[k] for k in rng.choice(len(items), min(N, len(items)), replace=False)]
cells = []
for tid, x0, y0, x1, y1, ar in pick:
    t = next(t for t in tiles if t["id"] == tid)
    nm = cv2.imread(os.path.join(work, "tiles", tid, "nm.png")); m = cv2.imread(os.path.join(work, "tiles", tid, "m.png"))
    a = np.load(os.path.join(bak, tid, "labels.npz"))["reg"] > 0; b = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["reg"] > 0
    cx, cy = (x0 + x1) // 2, (y0 + y1) // 2; h = max(40, (max(x1 - x0, y1 - y0) // 2) + 12)
    X0, Y0 = max(0, cx - h), max(0, cy - h); X1, Y1 = min(nm.shape[1], cx + h), min(nm.shape[0], cy + h)
    v = nm[Y0:Y1, X0:X1].copy(); add = (b & ~a)[Y0:Y1, X0:X1]; old = a[Y0:Y1, X0:X1]
    v2 = v.copy(); v2[add] = (0.35 * v2[add] + 0.65 * np.array([0, 0, 255])).astype(np.uint8)
    v2[old] = (0.6 * v2[old] + 0.4 * np.array([0, 200, 0])).astype(np.uint8)
    mm = m[Y0:Y1, X0:X1]
    cell = np.hstack([cv2.resize(v, (160, 160)), cv2.resize(v2, (160, 160)), cv2.resize(mm, (160, 160))])
    cv2.putText(cell, f"{tid} {x0 + t['ox']},{y0 + t['oy']}", (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (255, 255, 255), 1)
    cells.append(cell)
cols = 3
while len(cells) % cols: cells.append(np.zeros_like(cells[0]))
rows = [np.hstack(cells[i:i + cols] + []) for i in range(0, len(cells), cols)]
rows = [np.hstack([np.pad(c, ((2, 2), (2, 2), (0, 0))) for c in cells[i:i + cols]]) for i in range(0, len(cells), cols)]
cv2.imwrite(outp, np.vstack(rows))
