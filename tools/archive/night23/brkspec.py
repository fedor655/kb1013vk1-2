"""brkspec.py : joins for the broken metal lines that were confirmed by eye (indices into out/brk.json) -> out/spec113b.json"""
import json, numpy as np, cv2
J = [0,1,2,13,15,21,22,23,24,25,28,36,38,39,43,45,46,55,58,59,60,61,62,63,65,67,68,69,70,71,72,73,74,75,76,77,
 80,81,83,84,87,88,89,92,95,98,99,100,101,106,113,114,115,117,119,121,122,125,126,127,128,129,130,131,132,133,135,138,139,140,141,142,143,144,146,147,149,150,151,152,155,156,158,
 161,163,167,170,173,178,179,183,184,185,187,188,193,194,199,200,201,202,203,205,206,207,208,209,211,212,215,216,217,219,220,222,225,226,227,228,229,230,231,232,233,235,236,
 242,243,244,245,246,247,248,249,250,251,253,256,257,258,259,262,264,265,270,272,273,274,275,276,277,278,279,280]
O = json.load(open("../out/brk.json")); gM = np.load("gcompM.npy", mmap_mode="r"); gp = np.load("gpieceM.npy", mmap_mode="r"); out = []; bad = []
def inner(o, c):
    """a point well inside component c near the break"""
    r = 16; x0, y0 = o["x"] - r, o["y"] - r; g = np.asarray(gM[y0:y0 + 2 * r + 1, x0:x0 + 2 * r + 1]); p = np.asarray(gp[y0:y0 + 2 * r + 1, x0:x0 + 2 * r + 1])
    if c > 0: m = g == c
    else:                                             # orphan: the piece nearest to the break
        q = (g <= 0) & (p > 0); n, lb = cv2.connectedComponents(q.astype(np.uint8), connectivity=8); ys, xs = np.nonzero(q)
        other = (g == (o["cb"] if c == o["ca"] else o["ca"])) if max(o["ca"], o["cb"]) > 0 else None
        if not len(xs): return None
        cand = {}
        for v in range(1, n): yy, xx = np.nonzero(lb == v); cand[v] = float(((yy - r) ** 2 + (xx - r) ** 2).min())
        order = sorted(cand, key=cand.get); k = order[0] if (c == o["ca"] or max(o["ca"], o["cb"]) > 0) else (order[1] if len(order) > 1 else order[0]); m = lb == k
    d = cv2.distanceTransform(np.pad(m, 1).astype(np.uint8), cv2.DIST_L2, 3)[1:-1, 1:-1]; yy, xx = np.mgrid[-r:r + 1, -r:r + 1]; s = np.minimum(d, 2.5) * 6 - np.hypot(xx, yy); s[d < 1] = -99
    i = int(s.argmax()); y, x = divmod(i, 2 * r + 1)
    if d[y, x] < 1: return None
    ids = p[max(0, y - 1):y + 2, max(0, x - 1):x + 2].ravel(); ids = ids[ids > 0]; return x + x0, y + y0, int(np.bincount(ids - ids.min()).argmax() + ids.min())
for i in J:
    o = O[i]; a, b = inner(o, o["ca"]), inner(o, o["cb"])
    if a is None or b is None or a[2] == b[2]: bad.append((i, o["x"], o["y"], o["ca"], o["cb"], a, b)); continue
    out.append(["M", int(a[0]), int(a[1]), "M", int(b[0]), int(b[1]), "23 Dec: broken metal line (the photo shows one line)"])
print(len(out), "joins; problems:", bad); json.dump(dict(joins=out), open("../out/spec113b.json", "w", encoding="utf-8"), ensure_ascii=False)
