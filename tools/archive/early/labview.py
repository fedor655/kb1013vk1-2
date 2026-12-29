"""labview.py <work> x0 y0 x1 y1 K out.png : photo | metal pieces coloured | diffusion pieces coloured (sub-pieces), windows boxed"""
import sys, os, json
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1, K = map(int, sys.argv[2:7]); out = sys.argv[7]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
t = next(t for t in tiles if t["ox"] <= x0 and t["oy"] <= y0 and x1 <= t["ox"] + t["size"] and y1 <= t["oy"] + t["size"])
d = os.path.join(work, "tiles", t["id"]); ox, oy = t["ox"], t["oy"]
sl = (slice(y0 - oy, y1 - oy), slice(x0 - ox, x1 - ox))
nm = cv2.imread(os.path.join(d, "nm.png"))[sl]; m = cv2.imread(os.path.join(d, "m.png"))[sl]
z = np.load(os.path.join(d, "labels.npz")); reg, mreg = z["reg"][sl], z["mreg"][sl]
rng = np.random.default_rng(3)
def colour(lab, base):
    lut = rng.integers(60, 255, size=(lab.max() + 1, 3)).astype(np.uint8); lut[0] = 0
    c = lut[lab]; c[lab == 0] = (base * 0.35).astype(np.uint8)[lab == 0]; return c
A = colour(mreg, m); B = colour(reg, nm)
up = lambda a: cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
P1, P2, A, B = up(nm), up(m), up(A), up(B)
tn = json.load(open(os.path.join(d, "netlist.json")))
gates = {tr["id"] for tr in tn["transistors"]}
for w in tn["windows"]:
    gx0, gy0 = w["x0"] + ox, w["y0"] + oy
    if not (x0 <= gx0 < x1 and y0 <= gy0 < y1): continue
    p0 = ((gx0 - x0) * K, (gy0 - y0) * K); p1 = ((w["x1"] + ox - x0) * K - 1, (w["y1"] + oy - y0) * K - 1)
    col = (255, 255, 255) if w["type"] == "contact" else ((0, 220, 0) if w["id"] in gates else (0, 0, 255))
    for im in (P1, A, B): cv2.rectangle(im, p0, p1, col, 1)
# label numbers of metal pieces
for lab, im in ((mreg, A), (reg, B)):
    for k in np.unique(lab):
        if k == 0: continue
        ys, xs = np.nonzero(lab == k)
        if len(ys) < 30: continue
        i = len(ys) // 2
        cv2.putText(im, str(k), (int(xs[i] * K), int(ys[i] * K)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 2)
        cv2.putText(im, str(k), (int(xs[i] * K), int(ys[i] * K)), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (255, 255, 255), 1)
top = np.hstack([P1, np.full((P1.shape[0], 4, 3), 255, np.uint8), P2])
bot = np.hstack([B, np.full((P1.shape[0], 4, 3), 255, np.uint8), A])
cv2.imwrite(out, np.vstack([top, np.full((4, top.shape[1], 3), 255, np.uint8), bot]))
print(t["id"], out)
