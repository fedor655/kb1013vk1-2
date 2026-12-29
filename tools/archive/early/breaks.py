"""breaks.py <work> [maxgap] [out.json] : candidate false breaks of metal lines.
For every gate-only net (gates, no source/drain, no name) find metal of OTHER nets within maxgap px
(per tile, core area only), the closest pixel pair, and the metal-photo brightness along the gap
(Lm of the straight segment between the two pieces). Bright gaps (~ metal) are likely false breaks."""
import sys, os, json, pickle
from collections import defaultdict, Counter
import numpy as np, cv2
from scipy import ndimage as ndi
work = sys.argv[1]; maxgap = int(sys.argv[2]) if len(sys.argv) > 2 else 4
outp = sys.argv[3] if len(sys.argv) > 3 else os.path.join(work, "breaks.json")
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
T = nl["transistors"]
gates, sds = Counter(), Counter()
for t in T:
    if t["g"] is not None: gates[t["g"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: sds[t[k]] += 1
named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
gonly = {n for n in gates if n not in sds and n not in named}
print("gate-only nets", len(gonly), "gates on them", sum(gates[n] for n in gonly))
# metal label -> net, per tile
mnet = defaultdict(dict)
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[1] == "M":
        n = gid.get(int(comp[i]))
        if n is not None: mnet[k[0]][int(k[2])] = n
res = []
ker = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * maxgap + 1, 2 * maxgap + 1))
for t in tiles:
    tid = t["id"]; f = os.path.join(work, "tiles", tid, "sub.npz")
    if not os.path.exists(f) or tid not in mnet: continue
    sm = np.load(f)["smreg"]
    lut = np.zeros(int(sm.max()) + 1, np.int64) - 1
    for lab, n in mnet[tid].items():
        if lab < len(lut): lut[lab] = n
    NI = np.where(sm > 0, lut[sm], -1)
    cx0, cy0, cx1, cy1 = t["core"]; ox, oy = t["ox"], t["oy"]
    core = np.zeros(NI.shape, bool); core[cy0 - oy:cy1 - oy, cx0 - ox:cx1 - ox] = True
    m = cv2.imread(os.path.join(work, "tiles", tid, "m.png"))
    Lm = cv2.cvtColor(cv2.GaussianBlur(m, (3, 3), 0.8), cv2.COLOR_BGR2LAB)[..., 0].astype(np.float32)
    present = set(np.unique(NI[core]).tolist()) & gonly
    for n in present:
        mask = NI == n
        lab, nlab = ndi.label(mask)
        for j, sl in enumerate(ndi.find_objects(lab), 1):
            if sl is None: continue
            y0, y1 = max(0, sl[0].start - maxgap - 1), min(NI.shape[0], sl[0].stop + maxgap + 1)
            x0, x1 = max(0, sl[1].start - maxgap - 1), min(NI.shape[1], sl[1].stop + maxgap + 1)
            pm = (lab[y0:y1, x0:x1] == j)
            if not core[y0:y1, x0:x1][pm].any(): continue
            dil = cv2.dilate(pm.astype(np.uint8), ker).astype(bool)
            other = NI[y0:y1, x0:x1]
            cand = set(np.unique(other[dil & (other >= 0) & (other != n)]).tolist())
            if not cand: continue
            dt, ind = ndi.distance_transform_edt(~pm, return_indices=True)
            for o in cand:
                om = dil & (other == o)
                ys, xs = np.nonzero(om)
                k = int(np.argmin(dt[ys, xs])); by, bx = ys[k], xs[k]
                ay, ax = ind[0][by, bx], ind[1][by, bx]
                L = int(max(abs(by - ay), abs(bx - ax))) + 1
                py = np.round(np.linspace(ay, by, L + 1)).astype(int); px = np.round(np.linspace(ax, bx, L + 1)).astype(int)
                seg = Lm[y0 + py, x0 + px]
                res.append(dict(net=int(n), other=int(o), gap=round(float(dt[by, bx]), 2),
                                x=int(ox + x0 + (ax + bx) / 2), y=int(oy + y0 + (ay + by) / 2), tile=tid,
                                gmin=round(float(seg.min()), 1), gmean=round(float(seg.mean()), 1),
                                ngate=gates[n], o_sd=sds.get(o, 0), o_g=gates.get(o, 0), o_named=o in named))
json.dump(res, open(outp, "w"))
# one best candidate per gate-only net: prefer partners with source/drain, then the brightest gap
best = {}
for r in res:
    key = (r["o_sd"] > 0 or r["o_named"], r["gmin"], -r["gap"])
    if r["net"] not in best or key > best[r["net"]][0]: best[r["net"]] = (key, r)
print("gate-only nets with metal of another net within", maxgap, "px:", len(best))
h = Counter()
for _, r in best.values():
    h[("drv" if (r["o_sd"] or r["o_named"]) else "gonly", int(r["gmin"] // 20 * 20))] += 1
for k in sorted(h): print(k, h[k])
