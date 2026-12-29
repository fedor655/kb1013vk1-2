"""dirview.py <dir> K out.png : extract.py result of a single directory: photo with windows | metal pieces | diffusion pieces"""
import sys, os, json
import numpy as np, cv2
d, K, out = sys.argv[1], int(sys.argv[2]), sys.argv[3]
nm = cv2.imread(os.path.join(d, "nm.png")); m = cv2.imread(os.path.join(d, "m.png"))
z = np.load(os.path.join(d, "labels.npz")); reg, mreg = z["reg"], z["mreg"]
tn = json.load(open(os.path.join(d, "netlist.json")))
rng = np.random.default_rng(5)
def colour(lab, base):
    lut = rng.integers(60, 255, size=(lab.max() + 1, 3)).astype(np.uint8); lut[0] = 0
    c = lut[lab]; c[lab == 0] = (base * 0.35).astype(np.uint8)[lab == 0]; return c
up = lambda a: cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
P1, P2, A, B = up(nm), up(m), up(colour(mreg, m)), up(colour(reg, nm))
tr = {t["id"]: t for t in tn["transistors"]}
for w in tn["windows"]:
    p0 = (w["x0"] * K, w["y0"] * K); p1 = (w["x1"] * K - 1, w["y1"] * K - 1)
    if w["type"] == "contact": col = (255, 255, 255)
    elif w["id"] in tr: col = (0, 220, 0) if tr[w["id"]]["type"] == "n" else (0, 160, 255)
    else: col = (0, 0, 255)
    for im in (P1, P2, A, B): cv2.rectangle(im, p0, p1, col, 1)
    if w["id"] in tr or w["type"] != "contact":
        cv2.putText(P1, str(w["id"]), (p1[0] + 1, p0[1] + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 255), 1)
for lab, im in ((mreg, A), (reg, B)):
    for k in np.unique(lab):
        if k == 0: continue
        ys, xs = np.nonzero(lab == k)
        if len(ys) < 25: continue
        i = len(ys) // 2
        cv2.putText(im, str(k), (int(xs[i] * K), int(ys[i] * K)), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 0, 0), 2)
        cv2.putText(im, str(k), (int(xs[i] * K), int(ys[i] * K)), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (255, 255, 255), 1)
sep = lambda a: np.full((a.shape[0], 4, 3), 255, np.uint8)
top = np.hstack([P1, sep(P1), P2]); bot = np.hstack([B, sep(B), A])
cv2.imwrite(out, np.vstack([top, np.full((4, top.shape[1], 3), 255, np.uint8), bot])); print(out)
