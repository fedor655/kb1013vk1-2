"""breakscan.py <work> <netlist> [r=8] [out=breaks.json] [minr=0]: candidate broken wires.
For every gate-only net (gates, no source/drain, no name) the metal / diffusion pixels of other nets within r px
(gnetM / gnetD of the same build) are listed with the closest distance and the layer pair; candidates are nets that
have sources / drains (a driver could sit there).  Sorted by the number of gates the broken net feeds."""
import sys, os, json, collections
import numpy as np
from scipy import ndimage as ndi
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
work = a[0]; nl = json.load(open(a[1])); T = nl["transistors"]
R = int(opt.get("r", 8))
named = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
g, sd = collections.Counter(), collections.Counter()
for t in T:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1
gonly = [n for n in g if n is not None and n not in sd and n not in named]
gonly.sort(key=lambda n: -g[n])
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); D = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
H, W = M.shape
boxes = {}
for L, A in (("M", M), ("D", D)):
    # find_objects in horizontal bands to keep memory low
    step = 1024
    for y0 in range(0, H, step):
        band = np.asarray(A[y0:y0 + step]) + 1
        band[band < 0] = 0
        for i, sl in enumerate(ndi.find_objects(band)):
            if sl is None: continue
            n = i      # label i+1 -> net i
            ys, xs = sl
            b = (ys.start + y0, xs.start, ys.stop + y0, xs.stop)
            o = boxes.get(n)
            boxes[n] = b if o is None else (min(o[0], b[0]), min(o[1], b[1]), max(o[2], b[2]), max(o[3], b[3]))
print(f"{len(gonly)} gate-only nets ({sum(g[n] for n in gonly)} gates); boxes for {len(boxes)} nets")
pos = collections.defaultdict(list)
for t in T:
    pos[t["g"]].append((t["x"], t["y"]))
res = []
st = ndi.generate_binary_structure(2, 1)
for n in gonly:
    if n not in boxes: continue
    y0, x0, y1, x1 = boxes[n]
    y0, x0, y1, x1 = max(0, y0 - R), max(0, x0 - R), min(H, y1 + R), min(W, x1 + R)
    m = np.asarray(M[y0:y1, x0:x1]); d = np.asarray(D[y0:y1, x0:x1])
    own = (m == n) | (d == n)
    if not own.any(): continue
    dist = ndi.distance_transform_edt(~own)
    near = dist <= R
    cand = {}
    for L, A in (("M", m), ("D", d)):
        sel = near & (A >= 0) & (A != n)
        if not sel.any(): continue
        ids = A[sel]; dd = dist[sel]
        ys, xs = np.nonzero(sel)
        for k in np.unique(ids):
            k = int(k)
            if sd[k] == 0 and k not in named: continue
            mk = ids == k
            j = np.argmin(np.where(mk, dd, 1e9))
            dm = float(dd[j])
            # which layer of n is closest there
            yy, xx = ys[j], xs[j]
            win = own[max(0, yy - R):yy + R + 1, max(0, xx - R):xx + R + 1]
            lay_n = "M" if (m[max(0, yy - R):yy + R + 1, max(0, xx - R):xx + R + 1] == n).any() else "D"
            c = cand.get(k)
            if c is None or dm < c[0]: cand[k] = (dm, lay_n + L, int(xx + x0), int(yy + y0))
    lst = sorted(cand.items(), key=lambda kv: kv[1][0])[:6]
    gp = pos[n]
    res.append(dict(net=n, gates=g[n], at=[round(float(np.median([p[0] for p in gp]))), round(float(np.median([p[1] for p in gp])))],
                    box=[x0 + R, y0 + R, x1 - R, y1 - R],
                    cand=[dict(net=k, d=round(v[0], 1), lay=v[1], x=v[2], y=v[3], sd=sd[k], g=g[k], name=named.get(k)) for k, v in lst]))
json.dump(res, open(opt.get("out", "breaks.json"), "w"), indent=0)
for r in res[:int(opt.get("show", 60))]:
    cs = "  ".join(f"{c['net']}{'(' + c['name'] + ')' if c['name'] else ''}[{c['lay']} d{c['d']} @{c['x']},{c['y']} sd{c['sd']}]" for c in r["cand"][:4])
    print(f"net {r['net']:5d} g{r['gates']:3d} gates@{r['at'][0]},{r['at'][1]} box {r['box']}: {cs}")
