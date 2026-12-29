"""blend.py <work> x0 y0 x1 y1 K out.png [thr=150] [grid=10]: no-metal photo with the outline of the bright metal
(metal photo, L >= thr) drawn on it in red, plus a fine coordinate grid"""
import sys, os, json
import numpy as np, cv2
w = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); K = float(sys.argv[6]); out = sys.argv[7]
opt = dict(a.split("=", 1) for a in sys.argv[8:] if "=" in a)
tiles = json.load(open(os.path.join(w, "tiles", "tiles.json")))["tiles"]
def compose(L):
    img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for t in tiles:
        cx0, cy0, cx1, cy1 = t["core"]
        ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
        if ax0 >= ax1 or ay0 >= ay1: continue
        im = cv2.imread(os.path.join(w, "tiles", t["id"], L + ".png"))
        img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    return img
a = cv2.resize(compose("nm"), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
m = cv2.resize(compose("m"), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
L = cv2.cvtColor(cv2.GaussianBlur(m, (5, 5), 1.5), cv2.COLOR_BGR2LAB)[..., 0]
mask = (L >= int(opt.get("thr", 150))).astype(np.uint8)
cs, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
cv2.drawContours(a, cs, -1, (0, 0, 255), 1)
gs = int(opt.get("grid", 10))
for gx in range((x0 // gs + 1) * gs, x1, gs):
    X = int((gx - x0) * K); cv2.line(a, (X, 0), (X, 6 if gx % 50 else 14), (255, 255, 255), 1)
    if gx % 50 == 0: cv2.putText(a, str(gx), (X + 2, 24), cv2.FONT_HERSHEY_SIMPLEX, 0.42, (255, 255, 255), 1)
for gy in range((y0 // gs + 1) * gs, y1, gs):
    Y = int((gy - y0) * K); cv2.line(a, (0, Y), (6 if gy % 50 else 14, Y), (255, 255, 255), 1)
    cv2.putText(a, str(gy), (16, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (255, 255, 255), 1)
cv2.imwrite(out, a); print(out, a.shape)
