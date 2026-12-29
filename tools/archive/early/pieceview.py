"""pieceview.py <work> x0 y0 x1 y1 K out.png : nm | m photo with the egraph sub-pieces outlined
(diffusion yellow, metal green), contacts (red), transistors (cyan box; white tick = gate axis)
and window boxes by type (contact red, gate white, drop grey) from the tile netlists. Global coords."""
import sys, os, json
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1, K = map(int, sys.argv[2:7]); out = sys.argv[7]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
H, W = y1 - y0, x1 - x0
m = np.zeros((H, W, 3), np.uint8); nm = m.copy()
SD = np.zeros((H, W), np.int64); SM = np.zeros((H, W), np.int64)
wins, trs, cons = [], [], []
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ax0 >= ax1 or ay0 >= ay1: continue
    ox, oy = t["ox"], t["oy"]
    sl = (slice(ay0 - oy, ay1 - oy), slice(ax0 - ox, ax1 - ox)); dl = (slice(ay0 - y0, ay1 - y0), slice(ax0 - x0, ax1 - x0))
    m[dl] = cv2.imread(os.path.join(work, "tiles", t["id"], "m.png"))[sl]
    nm[dl] = cv2.imread(os.path.join(work, "tiles", t["id"], "nm.png"))[sl]
    z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
    salt = (abs(hash(t["id"])) % 997) * 100000
    SD[dl] = np.where(z["sreg"][sl] > 0, z["sreg"][sl] + salt, 0); SM[dl] = np.where(z["smreg"][sl] > 0, z["smreg"][sl] + salt, 0)
    tn = json.load(open(os.path.join(work, "tiles", t["id"], "netlist.json")))
    for w in tn["windows"]:
        gx, gy = w["cx"] + ox, w["cy"] + oy
        if ax0 <= gx < ax1 and ay0 <= gy < ay1: wins.append((w["x0"] + ox, w["y0"] + oy, w["x1"] + ox, w["y1"] + oy, w["type"]))
    for c in tn["contacts"]:
        gx, gy = c["x"] + ox, c["y"] + oy
        if ax0 <= gx < ax1 and ay0 <= gy < ay1: cons.append((gx, gy))
def edges(A):
    e = np.zeros(A.shape, bool)
    e[:, 1:] |= A[:, 1:] != A[:, :-1]; e[1:, :] |= A[1:, :] != A[:-1, :]
    return cv2.resize(e.astype(np.uint8), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST).astype(bool)
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
A = cv2.resize(nm, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC); B = cv2.resize(m, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
ed, em = edges(SD), edges(SM)
for I in (A, B):
    I[ed] = (0, 220, 255); I[em] = (0, 200, 0)
    for wx0, wy0, wx1, wy1, ty in wins:
        c = {"contact": (0, 0, 255), "gate": (255, 255, 255), "drop": (128, 128, 128)}.get(ty, (255, 0, 255))
        cv2.rectangle(I, ((wx0 - x0) * K, (wy0 - y0) * K), ((wx1 - x0) * K - 1, (wy1 - y0) * K - 1), c, 1)
    for gx, gy in cons:
        cv2.circle(I, (int((gx - x0) * K), int((gy - y0) * K)), 2 * K, (0, 0, 255), 1)
    for t in nl["transistors"]:
        if x0 <= t["x"] < x1 and y0 <= t["y"] < y1:
            X, Y = int((t["x"] - x0) * K), int((t["y"] - y0) * K)
            cv2.rectangle(I, (X - 3 * K, Y - 3 * K), (X + 3 * K, Y + 3 * K), (255, 255, 0), 1)
    gs = 10 if (x1 - x0) <= 200 else 20
    for x in range((x0 // gs + 1) * gs, x1, gs): cv2.putText(I, str(x), ((x - x0) * K + 2, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 0, 255), 1)
    for y in range((y0 // gs + 1) * gs, y1, gs): cv2.putText(I, str(y), (2, (y - y0) * K - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 0, 255), 1)
cv2.imwrite(out, np.vstack([A, B]) if W > H else np.hstack([A, B])); print(out)
