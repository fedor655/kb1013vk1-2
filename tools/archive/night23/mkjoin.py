"""mkjoin.py list.json out_spec.json i,j,k,... : joins for confirmed breaks (points deep inside both pieces, near the break)"""
import sys, json, numpy as np, cv2
O = json.load(open(sys.argv[1])); J = [int(v) for v in sys.argv[3].split(",")]; gM = np.load("gcompM.npy", mmap_mode="r"); gp = np.load("gpieceM.npy", mmap_mode="r"); out = []; bad = []
def pick(o, side):
    r = 18; x0, y0 = o["x"] - r, o["y"] - r; g = np.asarray(gM[y0:y0 + 2 * r + 1, x0:x0 + 2 * r + 1]).astype(np.int64); p = np.asarray(gp[y0:y0 + 2 * r + 1, x0:x0 + 2 * r + 1]).astype(np.int64); c = o["c" + side]
    if c > 0: m = g == c
    else:
        q = (g <= 0) & (p > 0); ids = np.unique(p[q]); yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; d = np.hypot(xx, yy); v = sorted((float(d[(p == i) & q].min()), int(i)) for i in ids)
        if not v: return None
        k = v[0][1] if side == "a" or o["ca"] > 0 else (v[1][1] if len(v) > 1 else v[0][1]); m = p == k
    dt = cv2.distanceTransform(np.pad(m, 1).astype(np.uint8), cv2.DIST_L2, 3)[1:-1, 1:-1]; best = None
    for y, x in zip(*np.nonzero(m)):
        a, b = max(0, y - 1), max(0, x - 1); q = p[a:y + 2, b:x + 2]; q = q[q > 0]; u, n = np.unique(q, return_counts=True)
        if u[n.argmax()] != p[y, x]: continue
        s = min(dt[y, x], 2.5) * 5 + n.max() - np.hypot(x - r, y - r)
        if best is None or s > best[0]: best = (s, int(x + x0), int(y + y0), int(p[y, x]))
    return best and best[1:]
for i in J:
    o = O[i]; a, b = pick(o, "a"), pick(o, "b")
    if not a or not b or a[2] == b[2]: bad.append((i, o["x"], o["y"], a, b)); continue
    out.append(["M", a[0], a[1], "M", b[0], b[1], "23 Dec: broken metal line (the photo shows one line)"])
print(len(out), "joins; problems", bad); json.dump(dict(joins=out), open(sys.argv[2], "w", encoding="utf-8"), ensure_ascii=False)
