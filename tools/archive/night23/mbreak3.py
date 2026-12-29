"""mbreak3.py : wide gaps along one line: two metal runs of different nets on the same rows (or columns), 10 ... 34 px apart, each running on for >= 14 px, line-like height -> out/mbreak3.json"""
import numpy as np, json, collections
gM = np.load("gcompM.npy", mmap_mode="r"); gp = np.load("gpieceM.npy", mmap_mode="r"); R = np.load("met_llr.npy", mmap_mode="r"); H, W = min(gM.shape[0], gp.shape[0], R.shape[0]), min(gM.shape[1], gp.shape[1], R.shape[1]); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; T = json.load(open("chip_netlist.json"))["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd"); sd = collections.Counter(t[k] for t in T for k in "sd")
M = np.asarray(gM[:H, :W]).astype(np.int64); P = np.asarray(gp[:H, :W]).astype(np.int64); I = np.where(M > 0, M, np.where(P > 0, -P, 0)); LR = np.asarray(R[:H, :W])
def scan(A, L, vert):
    prs = collections.defaultdict(list)
    for y in range(640, A.shape[0] - 10):
        r = A[y]; c = np.nonzero(np.diff(r))[0] + 1; b = np.r_[0, c]; e = np.r_[c, len(r)]; v = r[b]; k = v != 0; b, e, v = b[k], e[k], v[k]
        if len(v) < 2: continue
        g = b[1:] - e[:-1]; ln = e - b
        for i in np.nonzero((v[1:] != v[:-1]) & (g >= 10) & (g <= 34) & (ln[1:] >= 14) & (ln[:-1] >= 14))[0]: prs[(int(v[i]), int(v[i + 1]))].append((y, int(e[i]), int(b[i + 1])))
    out = []
    for (u, v), L_ in prs.items():
        L_ = np.array(L_); s = np.split(L_, np.nonzero(np.diff(L_[:, 0]) > 3)[0] + 1)
        for q in s:
            n = len(q)
            if not 4 <= n <= 16: continue
            y, x0, x1 = int(np.median(q[:, 0])), int(np.median(q[:, 1])), int(np.median(q[:, 2])); f = float((L[q[:, 0].min():q[:, 0].max() + 1, x0:x1] > 0).mean())
            a, b = gid.get(u) if u > 0 else None, gid.get(v) if v > 0 else None
            if a is not None and a == b: continue
            out.append(dict(x=(x0 + x1) // 2 if not vert else y, y=y if not vert else (x0 + x1) // 2, gap=x1 - x0, face=n, ax="v" if vert else "h", a=a, b=b, ca=u, cb=v, na=cnt.get(a, 0), nb=cnt.get(b, 0), da=sd.get(a, 0), db=sd.get(b, 0), metal=round(f, 2), p=[x0 - 4, y, x1 + 4, y] if not vert else [y, x0 - 4, y, x1 + 4]))
    return out
o = scan(I, LR, False) + scan(I.T, LR.T, True); arr = lambda q: (2440 < q["x"] < 7000 and 4700 < q["y"] < 6480) or (2560 < q["x"] < 6560 and 1560 < q["y"] < 2520)
o = [q for q in o if 1170 < q["x"] < 9330 and 640 < q["y"] < 7160 and not arr(q)]; o.sort(key=lambda q: (q["y"] // 300, q["x"])); print(len(o), collections.Counter(int(q["metal"] * 5) / 5 for q in o)); json.dump(o, open("../out/brk3.json", "w"))
for q in o[:12]: print(q)
