"""crosschk.py : for every 'cross' override, the diffusion pieces it joined and how much of each lies in the strip that carries the crossing"""
import json, numpy as np, collections
P = "D:/kb1013vk1-2"; O = json.load(open(P + "/chip/overrides_chip.json"))
gp = np.load("gpieceD.npy", mmap_mode="r"); lev = {t: np.load(f, mmap_mode="r") for t, f in ((88, "strips.npy"), (104, "strips_hi.npy"))}; info = {t: np.load(f) for t, f in ((88, "strips_info.npz"), (104, "strips_hi_info.npz"))}
out = []
for e in O["cross"]:
    x, y, r = int(round(e[0])), int(round(e[1])), e[2]; R = 14; q = np.asarray(gp[y - R:y + R + 1, x - R:x + R + 1]); ids = [int(v) for v in np.unique(q[q > 0])]; res = []
    for i in ids:
        ys, xs = np.nonzero(q == i); d = np.hypot(xs - R, ys - R).min()
        if d > 9: continue
        w = 60; Q = np.asarray(gp[max(0, y - w):y + w, max(0, x - w):x + w]) == i; S = np.asarray(lev[88][max(0, y - w):y + w, max(0, x - w):x + w]); s = S[Q]; s = s[s > 0]; u, c = np.unique(s, return_counts=True); k = int(u[c.argmax()]) if len(u) else 0
        res.append((i % 100000, int(Q.sum()), round(float(d), 1), k, round(float(c.max() / Q.sum()), 2) if len(u) else 0))
    out.append((x, y, res, e[3][:60]))
bad = [o for o in out if len(o[2]) != 2 or any(a[3] == 0 or a[4] < 0.6 for a in o[2]) or (len(o[2]) == 2 and o[2][0][3] != o[2][1][3])]
print(len(out), "crossings;", len(bad), "to look at"); [print(b) for b in bad]
