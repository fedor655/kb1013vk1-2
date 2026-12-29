"""crosschk2.py : diffusion pieces joined by the 'cross' overrides that lie in different closed strips (T=88 and T=104) -> out/crossbad.json"""
import json, pickle, numpy as np, sys
sys.path.insert(0, "D:/kb1013vk1-2/tools")
P = "D:/kb1013vk1-2"; O = json.load(open(P + "/chip/overrides_chip.json")); D = pickle.load(open("egraph.pkl", "rb")); key, E = D["key"], np.asarray(D["E"]); gp = np.load("gpieceD.npy", mmap_mode="r"); tiles = None
lev = [np.load(f, mmap_mode="r") for f in ("strips.npy", "strips_hi.npy")]; gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; C = np.load("egraph_comp.npy")
import egraph
KJ = egraph.KINDS.index("join"); out = []; seen = 0
def cells(k, x, y, w=70):
    t, L, i = k; Q = np.asarray(gp[max(0, y - w):y + w, max(0, x - w):x + w]); tn = int(t[1]) * 0; return Q
def tilebase():
    # piece number in gpieceD = tile index * 100000 + piece id; the order of the tiles as in gmaps.py
    ids = sorted({k[0] for k in key if isinstance(k, tuple) and len(k) == 3 and k[1] in ("M", "D")}, key=lambda t: tuple(int(v) for v in t[1:].split("_"))); return ids
order = tilebase()
for e in O["cross"]:
    x, y = float(e[0]), float(e[1]); X, Y = int(round(x)), int(round(y)); m = np.nonzero((E[:, 2].astype(int) == KJ) & (np.abs(E[:, 3] - x) < 0.6) & (np.abs(E[:, 4] - y) < 0.6))[0]
    for i in m:
        a, b = key[int(E[i, 0])], key[int(E[i, 1])]
        if a[1] != "D" or b[1] != "D": continue
        seen += 1; R = []
        for k in (a, b):
            Q = np.asarray(gp[max(0, Y - 70):Y + 70, max(0, X - 70):X + 70]); c = (Q % 100000 == k[2]) & (Q > 0); tid = np.unique(Q[c] // 100000); best = None
            for t in tid:                       # tile whose piece of that number lies closest to the point
                cc = Q == t * 100000 + k[2]; ys, xs = np.nonzero(cc); d = np.hypot(xs - 70, ys - 70).min()
                if best is None or d < best[0]: best = (d, cc)
            if best is None: R.append((k, None)); continue
            cc = best[1]; r = [k[2], int(cc.sum()), round(float(best[0]), 1)]
            for st in lev:
                s = np.asarray(st[max(0, Y - 70):Y + 70, max(0, X - 70):X + 70])[cc]; s = s[s > 0]; u, n = np.unique(s, return_counts=True); r.append(int(u[n.argmax()]) if len(u) else 0)
            R.append(r)
        bad = R[0][1] is None or R[1][1] is None or (R[0][3] != R[1][3] and R[0][4] != R[1][4])
        if bad: out.append(dict(x=X, y=Y, a=R[0], b=R[1])); print(X, Y, R, e[3][9:70])
print(len(O["cross"]), "crossings,", seen, "strip joins,", len(out), "between different strips"); json.dump(out, open("../out/crossbad.json", "w"))
