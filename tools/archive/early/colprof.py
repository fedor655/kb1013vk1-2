# colprof.py work tile gx gy0 gy1 [h]  -- metal L, no-metal L, step, vert_edge along a column (or row with h)
import sys, os, json, numpy as np, cv2
work, tid = sys.argv[1], sys.argv[2]; gx, g0, g1 = map(int, sys.argv[3:6]); horiz = len(sys.argv) > 6
t = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}[tid]
d = os.path.join(work, "tiles", tid); ox, oy = t["ox"], t["oy"]
m = cv2.imread(os.path.join(d, "m.png")); nm = cv2.imread(os.path.join(d, "nm.png"))
Lm = cv2.cvtColor(cv2.GaussianBlur(m, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0]
lab = cv2.cvtColor(cv2.GaussianBlur(nm, (3, 3), 0.8), cv2.COLOR_BGR2LAB); L = lab[..., 0]
z = np.load(os.path.join(d, "labels.npz")); mreg = z["mreg"]
gxs = cv2.Sobel(L, cv2.CV_32F, 1, 0); gys = cv2.Sobel(L, cv2.CV_32F, 0, 1)
ve = cv2.GaussianBlur(gxs * gxs, (0, 0), 2.5) > cv2.GaussianBlur(gys * gys, (0, 0), 2.5)
cV = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((11, 1), np.uint8)); cH = cv2.morphologyEx(Lm, cv2.MORPH_CLOSE, np.ones((1, 11), np.uint8))
for g in range(g0, g1):
    if horiz: y, x = gx - oy, g - ox
    else: x, y = gx - ox, g - oy
    print(g, "Lm", Lm[y, x], "L", L[y, x], "ve", int(ve[y, x]), "cV", cV[y, x], "cH", cH[y, x], "mreg", mreg[y, x])
