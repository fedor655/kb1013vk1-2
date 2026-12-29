"""netmap.py <work> <out.png> <step> [x0 y0 x1 y1] net:color ... : overview of whole nets on the die.
The metal photo is subsampled by `step`; metal pixels of each net (gnetM) are painted in its colour
(dilated so thin lines survive the subsampling), diffusion pixels (gnetD) in a darker shade; the net's
transistor terminals are marked: gate = small dot, source / drain = ring.
colors: r g b y m c o w."""
import sys, os, json
import numpy as np, cv2
work, outp, step = sys.argv[1], sys.argv[2], int(sys.argv[3])
rest = sys.argv[4:]
box = None
if len(rest) >= 4 and all(a.lstrip("-").isdigit() for a in rest[:4]):
    box = list(map(int, rest[:4])); rest = rest[4:]
C = dict(r=(0, 0, 255), g=(0, 220, 0), b=(255, 100, 0), y=(0, 230, 255), m=(255, 0, 255), c=(255, 255, 0),
         o=(0, 140, 255), w=(255, 255, 255))
nets = [(int(a.split(":")[0]), C[a.split(":")[1]]) for a in rest]
gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
gM = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
H, W = gM.shape
x0, y0, x1, y1 = box if box else (0, 0, W, H)
x1 = min(x1, W); y1 = min(y1, H)
bg = np.ascontiguousarray(gm[y0:y1:step, x0:x1:step]).copy()
bg = (bg * 0.55).astype(np.uint8)
hh, ww = bg.shape[:2]
for n, col in nets:
    mM = np.zeros((hh, ww), bool); mD = np.zeros((hh, ww), bool)
    # max-pool by bands to keep memory low
    for yy in range(y0, y1, 512):
        yb = min(y1, yy + 512)
        bm = np.asarray(gM[yy:yb, x0:x1]) == n; bd = np.asarray(gD[yy:yb, x0:x1]) == n
        r0 = (yy - y0) // step
        for k, (src, dst) in enumerate(((bm, mM), (bd, mD))):
            if not src.any(): continue
            ys, xs = np.nonzero(src)
            dst[np.minimum((ys + yy - y0) // step, hh - 1), np.minimum(xs // step, ww - 1)] = True
    k3 = np.ones((3, 3), np.uint8)
    mM = cv2.dilate(mM.astype(np.uint8), k3).astype(bool); mD = cv2.dilate(mD.astype(np.uint8), k3).astype(bool)
    bg[mD] = (np.array(col) * 0.5).astype(np.uint8)
    bg[mM] = col
nl = json.load(open(os.environ.get("NETLIST") or os.path.join(work, "chip_netlist.json")))
want = {n: c for n, c in nets}
for t in nl["transistors"]:
    X, Y = int((t["x"] - x0) / step), int((t["y"] - y0) / step)
    if not (0 <= X < ww and 0 <= Y < hh): continue
    if t["g"] in want: cv2.circle(bg, (X, Y), 1, (255, 255, 255), -1)
    for k in ("s", "d"):
        if t[k] in want: cv2.circle(bg, (X, Y), 4, want[t[k]], 1)
for gx in range((x0 // 500 + 1) * 500, x1, 500):
    X = (gx - x0) // step
    cv2.line(bg, (X, 0), (X, 8), (0, 0, 255), 1); cv2.putText(bg, str(gx), (X + 2, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
for gy in range((y0 // 500 + 1) * 500, y1, 500):
    Y = (gy - y0) // step
    cv2.line(bg, (0, Y), (8, Y), (0, 0, 255), 1); cv2.putText(bg, str(gy), (10, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
cv2.imwrite(outp, bg)
print(outp, bg.shape)
