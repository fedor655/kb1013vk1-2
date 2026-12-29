"""undr.py : nets that only drive gates (no source / drain on them): size, layers, places of the gates, extent -> out/undr.json"""
import json, collections, numpy as np
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; g, sd = collections.defaultdict(list), collections.Counter()
for t in T:
    if t["g"] is not None: g[t["g"]].append(t)
    for k in "sd":
        if t[k] is not None: sd[t[k]] += 1
gM, gD = np.load("gnetM.npy", mmap_mode="r"), np.load("gnetD.npy", mmap_mode="r"); H, W = min(gM.shape[0], gD.shape[0]), min(gM.shape[1], gD.shape[1]); U = [n for n in g if not sd[n] and n not in nm]; box = {}
for L, a in (("M", gM), ("D", gD)):
    for y in range(0, H, 512):
        q = np.asarray(a[y:min(H, y + 512), :W]); m = np.isin(q, U); ys, xs = np.nonzero(m)
        for v in np.unique(q[m]).tolist():
            k = q[ys, xs] == v; b = box.setdefault((v, L), [99999, 99999, 0, 0, 0]); b[0] = min(b[0], int(xs[k].min())); b[1] = min(b[1], int(ys[k].min()) + y); b[2] = max(b[2], int(xs[k].max())); b[3] = max(b[3], int(ys[k].max()) + y); b[4] += int(k.sum())
out = [dict(net=n, gates=[(t["x"], t["y"], t["type"], t["tile"]) for t in g[n]], M=box.get((n, "M")), D=box.get((n, "D"))) for n in U]; out.sort(key=lambda o: -len(o["gates"])); json.dump(out, open("../out/undr.json", "w"))
print(len(out), "nets,", sum(len(o["gates"]) for o in out), "gates")
for o in out: print(o["net"], len(o["gates"]), [(q[0], q[1], q[2]) for q in o["gates"][:3]], "M", o["M"], "D", o["D"])
