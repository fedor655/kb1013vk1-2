"""deadfix.py : for every transistor side that ends nowhere: the closed strip beside the window, the nets of the pieces lying in that strip, the contact squares at its ends with the metal above them -> out/deadfix.json"""
import json, sys, numpy as np, collections, math
from scipy.spatial import cKDTree
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; f = lambda n: nm.get(n, n); gc = collections.Counter(t["g"] for t in T); sd = collections.Counter(t[k] for t in T for k in "sd"); cnt = collections.Counter(t[k] for t in T for k in "gsd")
LV = (88, 96, 104, 112, 120, 128); M = {k: np.load(f"lev_{k}.npy", mmap_mode="r") for k in LV}; ST = {k: np.load(f"lev_{k}.npz")["st"] for k in LV}; gD, gM = np.load("gnetD.npy", mmap_mode="r"), np.load("gnetM.npy", mmap_mode="r"); A = json.load(open("../out/allct.json")); H, W = gM.shape
skip = lambda x, y: (2480 < x < 2520 and 5000 < y < 6500) or (6455 < y < 6480 and 2520 < x < 6740) or 7265 < x < 7277 or (2285 < x < 2297 and 6100 < y < 6400)
out = []
for t in T:
    if t["tile"] in ("ROM", "ROMT", "RAM") or skip(t["x"], t["y"]): continue
    x, y = t["x"], t["y"]; w, h, _ = t["win"] or (7, 5, 30)
    dead = [t[k] for k in "sd" if t[k] not in nm and gc[t[k]] == 0 and sd[t[k]] == 1]
    if not dead: continue
    side = []
    for dx, dy in (((0, -1), (0, 1)) if t["orient"] == "v" else ((-1, 0), (1, 0))):
        v = collections.Counter(); best = None
        for k in LV:                                             # lowest level at which the strip beside the window is closed (< 20000 px)
            v = collections.Counter()
            for off in (-2, -1, 0, 1, 2):
                for s in range(3, 16):
                    xx, yy = int(round(x + dx * (w / 2 + s) + (off if dy else 0))), int(round(y + dy * (h / 2 + s) + (off if dx else 0)))
                    if not (0 <= xx < W and 0 <= yy < H): break
                    z = int(M[k][yy, xx])
                    if z: v[z] += 1; break
            if v and int(ST[k][v.most_common(1)[0][0]][4]) < 20000: best = (k, v.most_common(1)[0][0]); break
        if best is None: side.append(None); continue
        k, z = best; a, b, ww, hh, n = (int(q) for q in ST[k][z]); m = np.asarray(M[k][b:b + hh, a:a + ww]) == z; hh2, ww2 = m.shape; g = np.asarray(gD[b:b + hh2, a:a + ww2]); m2 = m[:g.shape[0], :g.shape[1]]; q = g[m2]; q = q[q >= 0]; nets = {str(f(int(u))): int(c) for u, c in zip(*np.unique(q, return_counts=True)) if c >= 15}
        ys, xs = np.nonzero(m); tr = cKDTree(np.stack([xs + a, ys + b], 1)); ct = []
        for o in A:
            if not (a - 30 < o["x"] < a + ww + 30 and b - 30 < o["y"] < b + hh + 30): continue
            d = tr.query((o["x"], o["y"]))[0] - max(o["w"], o["h"]) / 2
            if d < 8.5: ct.append((round(float(d), 1), o["x"], o["y"], str(f(o["metal"])), o["linked"]))
        side.append(dict(lev=k, area=n, box=[a, b, ww, hh], nets=nets, ct=sorted(ct)[:4]))
    out.append(dict(x=x, y=y, type=t["type"], o=t["orient"], g=str(f(t["g"])), s=str(f(t["s"])), d=str(f(t["d"])), dead=[str(v) for v in dead], side=side))
json.dump(out, open("../out/deadfix.json", "w")); print(len(out))
for o in sorted(out, key=lambda o: (o["y"] // 200, o["x"])):
    print(o["type"], (o["x"], o["y"]), o["o"], "g", o["g"], "s/d", o["s"], o["d"], "DEAD", ",".join(o["dead"]))
    for nme, s in zip(("up/left ", "dn/right"), o["side"]): print("     ", nme, "none" if s is None else f"T{s['lev']} area {s['area']} box {s['box']} nets {s['nets']} contacts {s['ct']}")
