"""ctstrip2.py : closed strips (field areas and slivers left out) and all contacts on their frames: strips whose contacts / pieces / devices carry different nets -> out/ctstrip2.json"""
import json, sys, numpy as np, collections, pickle
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
lo, hi, ilo, ihi, flo, fhi = strips.load_maps("."); MP = (lo, hi); IN = (ilo, ihi); FL = (flo, fhi)
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; f = lambda n: nm.get(n, n); cnt = collections.Counter(t[k] for t in T for k in "gsd"); A = json.load(open("../out/allct.json")); gD = np.load("gnetD.npy", mmap_mode="r"); H, W = gD.shape
D = pickle.load(open("egraph.pkl", "rb")); key = D["key"]; C = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
snet = {(k[1], k[2]): gid.get(int(C[i])) for i, k in enumerate(key) if isinstance(k, tuple) and k[0] == "STRIP"}      # strips used as nodes by the builder
arr = lambda x, y: (2440 < x < 7000 and 4690 < y < 6500) or (2560 < x < 6560 and 1560 < y < 2520)
touch = collections.defaultdict(list); G = 5.6
for o in A:
    if o["metal"] is None or arr(o["x"], o["y"]): continue
    x, y, w, h = o["x"], o["y"], o["w"], o["h"]; R = int(max(w, h) / 2 + G + 2); x0, y0 = int(x) - R, int(y) - R
    if x0 < 0 or y0 < 0 or x0 + 2 * R >= W or y0 + 2 * R >= H: continue
    yy, xx = np.mgrid[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1]; d = np.maximum(np.maximum(np.abs(xx - x) - w / 2, np.abs(yy - y) - h / 2), 0)
    for q in (0, 1):
        z_ = np.asarray(MP[q][y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1])
        for z in np.unique(z_[(z_ > 0) & (d > 1) & (d <= G)]).tolist():
            st = IN[q]["st"][z]; n = int(st[4])
            if FL[q][z] or n > 20000 or n < 40 or min(int(st[2]), int(st[3])) < 4: continue
            m = (z_ == z) & (d <= G)
            if m.sum() < 10: continue
            if q == 1:                       # the lower level already gives this strip
                p = np.asarray(lo[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1])[z_ == z]; p = p[p > 0]
                if len(p):
                    b = int(np.bincount(p).argmax())
                    if not flo[b] and int(ilo["st"][b][4]) <= 20000: continue
            touch[(q, z)].append((round(float(d[z_ == z].min()), 1), x, y, o["metal"], o["linked"]))
out = []
for (q, z), L in touch.items():
    a, b, w, h, n = (int(v) for v in IN[q]["st"][z]); m = np.asarray(MP[q][b:b + h, a:a + w]) == z; g = np.asarray(gD[b:b + h, a:a + w]); m = m[:g.shape[0], :g.shape[1]]; v = g[m]; v = v[v >= 0]; u, c = np.unique(v, return_counts=True); P = {int(i): int(j) for i, j in zip(u, c) if j >= max(8, .02 * n)}
    if (q, z) in snet and snet[(q, z)] is not None: P.setdefault(snet[(q, z)], 0)
    S = set(P); bad = [t for t in L if t[3] not in S] if S else ([t for t in L if t[3] != L[0][3]] and L)
    if not bad: continue
    out.append(dict(lev=q, lab=z, box=[a, b, w, h], area=n, nets={str(f(i)): [j, cnt.get(i, 0)] for i, j in P.items()}, ct=[(t[0], t[1], t[2], str(f(t[3])), cnt.get(t[3], 0), t[4]) for t in L], bad=len(bad)))
out.sort(key=lambda o: (o["box"][1] // 200, o["box"][0])); json.dump(out, open("../out/ctstrip2.json", "w")); print(len(out))
for o in out: print("SH"[o["lev"]], o["box"], o["area"], "nets", o["nets"], "| contacts", o["ct"][:5])
