"""pairs.py <work> [maxd] [out.json] : undriven gate nets (gates, no S/D, no name; >= 2 gates) next to
"orphan outputs" (nets with 1..8 S/D terminals, no gates, no name) within maxd px, in any layer pair.
Per (gate net, output net) the closest pixel pair (global), layers, the metal-photo brightness along the
gap. Sorted by the gate net's size. The classic false break: a line cut from its driver."""
import sys, os, json, pickle
from collections import defaultdict, Counter
import numpy as np, cv2
work = sys.argv[1]; maxd = float(sys.argv[2]) if len(sys.argv) > 2 else 6
outp = sys.argv[3] if len(sys.argv) > 3 else os.path.join(work, "pairs.json")
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
T = nl["transistors"]
gates, sds, ty = Counter(), Counter(), defaultdict(Counter)
for t in T:
    if t["g"] is not None: gates[t["g"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: sds[t[k]] += 1; ty[t[k]][t["type"]] += 1
named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
G = {n for n in gates if n not in sds and n not in named and gates[n] >= 2}
O = {n for n in sds if not gates.get(n) and n not in named and sds[n] <= 8}
print("undriven gate nets (>=2 gates):", len(G), " orphan outputs:", len(O))
pmap = defaultdict(dict)       # tile -> (L, label) -> net
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[1] in ("M", "D") and isinstance(k[0], str):
        n = gid.get(int(comp[i]))
        if n is not None: pmap[k[0]][(k[1], int(k[2]))] = n
best = {}
for t in tiles:
    z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
    c = t["core"]; ox, oy = t["ox"], t["oy"]
    x0, x1, y0, y1 = c[0] - ox, c[2] - ox, c[1] - oy, c[3] - oy
    mp = pmap[t["id"]]
    lm = Image = None
    layers = {}
    for L, arr in (("M", z["smreg"]), ("D", z["sreg"])):
        a = arr[y0:y1, x0:x1]
        mx = int(a.max()) + 1
        lut = np.full(mx, -1, np.int64)
        for (L_, lab), n in mp.items():
            if L_ == L and lab < mx: lut[lab] = n
        layers[L] = lut[a]
    m = cv2.imread(os.path.join(work, "tiles", t["id"], "m.png"))
    Lm = cv2.cvtColor(m, cv2.COLOR_BGR2LAB)[..., 0][y0:y1, x0:x1]
    for Lo in ("M", "D"):
        net_o = layers[Lo]
        isO = np.isin(net_o, list(O)) if len(O) else np.zeros(net_o.shape, bool)
        if not isO.any(): continue
        src = (~isO).astype(np.uint8)
        dist, lab = cv2.distanceTransformWithLabels(src, cv2.DIST_L2, 5, labelType=cv2.DIST_LABEL_PIXEL)
        # pixel index of each label
        ys, xs = np.nonzero(isO)
        idx = np.zeros(lab.max() + 1, np.int64) - 1
        idx[lab[ys, xs]] = ys * isO.shape[1] + xs
        for Lg in ("M", "D"):
            net_g = layers[Lg]
            isG = np.isin(net_g, list(G))
            sel = isG & (dist <= maxd)
            if not sel.any(): continue
            gy, gx = np.nonzero(sel)
            dd = dist[gy, gx]; pi = idx[lab[gy, gx]]
            oy_, ox_ = pi // isO.shape[1], pi % isO.shape[1]
            for a_, b_, d_, py, px, qy, qx in zip(net_g[gy, gx].tolist(), net_o[oy_, ox_].tolist(), dd.tolist(),
                                                   gy.tolist(), gx.tolist(), oy_.tolist(), ox_.tolist()):
                key = (a_, b_)
                if key not in best or d_ < best[key][0]:
                    best[key] = (d_, Lg, Lo, px + c[0], py + c[1], qx + c[0], qy + c[1], t["id"])
    # brightness along the gap filled in below (needs the tile image): store per tile
    for key, v in list(best.items()):
        if v[7] == t["id"] and len(v) == 8:
            _, Lg, Lo, gx_, gy_, qx_, qy_, _t = v
            n_ = int(max(abs(qx_ - gx_), abs(qy_ - gy_))) + 1
            xs_ = np.linspace(gx_, qx_, n_).round().astype(int) - c[0]; ys_ = np.linspace(gy_, qy_, n_).round().astype(int) - c[1]
            ok = (xs_ >= 0) & (ys_ >= 0) & (xs_ < Lm.shape[1]) & (ys_ < Lm.shape[0])
            gapL = int(Lm[ys_[ok], xs_[ok]].min()) if ok.any() else -1
            best[key] = v + (gapL,)
rows = []
for (gn, on), v in best.items():
    d_, Lg, Lo, gx_, gy_, qx_, qy_, tid = v[:8]; gapL = v[8] if len(v) > 8 else -1
    rows.append(dict(g=gn, o=on, gates=gates[gn], o_sd=sds[on], o_types=dict(ty[on]), d=round(d_, 1), Lg=Lg, Lo=Lo,
                     gxy=[gx_, gy_], oxy=[qx_, qy_], gapL=gapL, tile=tid))
rows.sort(key=lambda r: (-r["gates"], r["d"]))
json.dump(rows, open(outp, "w"), indent=0)
byg = defaultdict(list)
for r in rows: byg[r["g"]].append(r)
print("gate nets with an orphan output within", maxd, "px:", len(byg), " gates on them:", sum(gates[g] for g in byg))
for g in sorted(byg, key=lambda g: -gates[g])[:40]:
    rs = sorted(byg[g], key=lambda r: r["d"])[:3]
    print(f"net {g:5d} gates {gates[g]:3d}: " + "; ".join(f"o{r['o']} {r['o_types']} d {r['d']} {r['Lg']}-{r['Lo']} at {r['gxy']} gapL {r['gapL']}" for r in rs))
