"""Debug view of a die region: windows as extracted, plus one net painted.

Usage: python -I viewwin.py <work> x0 y0 x1 y1 zoom out.png [--net N]
Left: no-metal photo; contacts white boxes, gates green boxes with a tick towards the
source/drain sides (orientation), unmatched gate windows red. Right: metal photo with the
net's diffusion (yellow) and metal (magenta) painted half-transparent (egraph build first).
"""
import sys, os, json, pickle
import numpy as np
import cv2

work = sys.argv[1]; x0, y0, x1, y1, K = map(int, sys.argv[2:7]); out = sys.argv[7]
net = int(sys.argv[sys.argv.index("--net") + 1]) if "--net" in sys.argv else None
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
t = next(t for t in tiles if t["ox"] <= x0 and t["oy"] <= y0 and x1 <= t["ox"] + t["size"] and y1 <= t["oy"] + t["size"])
d = os.path.join(work, "tiles", t["id"]); ox, oy = t["ox"], t["oy"]
sl = (slice(y0 - oy, y1 - oy), slice(x0 - ox, x1 - ox))
nm = cv2.imread(os.path.join(d, "nm.png"))[sl].copy(); m = cv2.imread(os.path.join(d, "m.png"))[sl].copy()
if net is not None:
    D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb")); comp = np.load(os.path.join(work, "egraph_comp.npy"))
    gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
    cid = next(c for c, n in gid.items() if n == net)
    z = np.load(os.path.join(d, "sub.npz")); reg, mreg = z["sreg"][sl], z["smreg"][sl]
    dl = {k[2] for i, k in enumerate(D["key"]) if k[0] == t["id"] and k[1] == "D" and comp[i] == cid}
    ml = {k[2] for i, k in enumerate(D["key"]) if k[0] == t["id"] and k[1] == "M" and comp[i] == cid}
    for arr, labs, col in ((mreg, ml, (255, 0, 255)), (reg, dl, (0, 230, 255))):
        mk = np.isin(arr, list(labs))
        m[mk] = (0.45 * m[mk] + 0.55 * np.array(col)).astype(np.uint8)
up = lambda a: cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
L, R = up(nm), up(m)
tn = json.load(open(os.path.join(d, "netlist.json")))
gates = {tr["id"]: tr for tr in tn["transistors"]}
for w in tn["windows"]:
    gx0, gy0 = w["x0"] + ox, w["y0"] + oy
    if not (x0 <= gx0 < x1 and y0 <= gy0 < y1): continue
    p0 = ((gx0 - x0) * K, (gy0 - y0) * K); p1 = ((w["x1"] + ox - x0) * K - 1, (w["y1"] + oy - y0) * K - 1)
    if w["type"] == "contact": col = (255, 255, 255)
    elif w["id"] in gates: col = (0, 220, 0)
    else: col = (0, 0, 255)
    for im in (L, R): cv2.rectangle(im, p0, p1, col, 1)
    tr = gates.get(w["id"])
    if tr and w["type"] != "contact":
        cx, cy = (p0[0] + p1[0]) // 2, (p0[1] + p1[1]) // 2
        dx, dy = (0, 3 * K) if tr["orient"] == "v" else (3 * K, 0)
        cv2.line(L, (cx - dx - (p1[0]-p0[0])//2*(dx>0), cy - dy - (p1[1]-p0[1])//2*(dy>0)),
                 (cx + dx + (p1[0]-p0[0])//2*(dx>0), cy + dy + (p1[1]-p0[1])//2*(dy>0)), (0, 220, 0), 1)
        cv2.putText(L, tr["type"], (p1[0] + 2, p0[1] + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 255, 0), 1)
cv2.imwrite(out, np.hstack([L, np.full((L.shape[0], 6, 3), 255, np.uint8), R]))
print(t["id"])
