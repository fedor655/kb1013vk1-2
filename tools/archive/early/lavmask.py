"""lavmask.py <work> x0 y0 x1 y1 K out [athr=128] : nm photo with lavender (Lab A >= athr) pixels tinted red, dark (L<90) black."""
import sys, os, json
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); K = float(sys.argv[6]); out = sys.argv[7]
athr = int(sys.argv[8]) if len(sys.argv) > 8 else 128
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ax0 >= ax1 or ay0 >= ay1: continue
    im = cv2.imread(os.path.join(work, "tiles", t["id"], "nm.png"))
    img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
lab = cv2.cvtColor(img, cv2.COLOR_BGR2LAB)
o = np.full_like(img, 235)
o[lab[..., 0] < 100] = (40, 40, 40)
lav = (lab[..., 1] >= athr) & (lab[..., 0] >= 100)
o[lav] = (60, 60, 230)
o[(lab[..., 0] >= 172) & ~lav] = (255, 255, 255)
mid = (lab[..., 0] >= 100) & (lab[..., 0] < 172) & ~lav
o[mid] = (200, 190, 120)
o = cv2.resize(o, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
for gx in range((x0 // 10 + 1) * 10, x1, 10):
    X = int((gx - x0) * K); cv2.line(o, (X, 0), (X, 5), (0, 0, 255), 1)
    if gx % 20 == 0: cv2.putText(o, str(gx), (X + 2, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 0, 255), 1)
for gy in range((y0 // 10 + 1) * 10, y1, 10):
    Y = int((gy - y0) * K); cv2.line(o, (0, Y), (5, Y), (0, 0, 255), 1)
    if gy % 20 == 0: cv2.putText(o, str(gy), (7, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 0, 255), 1)
if len(sys.argv) > 9 and sys.argv[9] == "stack":
    m = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for t in tiles:
        cx0, cy0, cx1, cy1 = t["core"]
        ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
        if ax0 >= ax1 or ay0 >= ay1: continue
        im = cv2.imread(os.path.join(work, "tiles", t["id"], "m.png"))
        m[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    m = cv2.resize(m, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    for gx in range((x0 // 10 + 1) * 10, x1, 10):
        X = int((gx - x0) * K); cv2.line(m, (X, 0), (X, 5), (0, 0, 255), 1)
        if gx % 20 == 0: cv2.putText(m, str(gx), (X + 2, 13), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 0, 255), 1)
    for gy in range((y0 // 10 + 1) * 10, y1, 10):
        Y = int((gy - y0) * K); cv2.line(m, (0, Y), (5, Y), (0, 0, 255), 1)
        if gy % 20 == 0: cv2.putText(m, str(gy), (7, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 0, 255), 1)
    o = np.vstack([o, np.full((4, o.shape[1], 3), 255, np.uint8), m])
cv2.imwrite(out, o); print(out, o.shape)
