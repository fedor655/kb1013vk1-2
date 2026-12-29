"""padnets.py <work> : for every bond pad (pads2.json + EXTRA) the metal pieces touching its edge:
egraph component, net id (if the component is a net of chip_netlist), the net's transistor terminals,
and the component's extent. Writes padnets.json."""
import sys, os, json, math
from collections import Counter
import numpy as np
from scipy import ndimage as ndi
work = sys.argv[1]
pads = json.load(open(os.path.join(work, "pads2.json")))
EXTRA = [(1055, 2525, 1265, 2710), (1055, 2845, 1265, 3025), (1055, 3105, 1265, 3295), (1052, 3450, 1265, 3612),
         (1052, 3698, 1265, 3880), (1045, 5335, 1266, 5521), (9158, 2403, 9366, 2627), (9150, 3020, 9365, 3262),
         (4925, 6985, 5095, 7196)]
for x0, y0, x1, y1 in EXTRA:
    pads.append(dict(x=(x0 + x1) // 2, y=(y0 + y1) // 2, x0=x0, y0=y0, x1=x1, y1=y1, fill=None, ball=None, extra=True))
DIE = (850, 400, 9600, 7400)
cxd, cyd = (DIE[0] + DIE[2]) / 2, (DIE[1] + DIE[3]) / 2
# clockwise from the top-left corner: top (x up), right (y up), bottom (x down), left (y down)
def side(p):
    d = dict(top=p["y"] - DIE[1], bottom=DIE[3] - p["y"], left=p["x"] - DIE[0], right=DIE[2] - p["x"])
    return min(d, key=d.get)
order = {"top": 0, "right": 1, "bottom": 2, "left": 3}
def key(p):
    s = side(p)
    return (order[s], p["x"] if s == "top" else p["y"] if s == "right" else -p["x"] if s == "bottom" else -p["y"])
pads.sort(key=key)
cM = np.load(os.path.join(work, "gcompM.npy"), mmap_mode="r")
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
g, sd = Counter(), Counter()
for t in nl["transistors"]:
    if t["g"] is not None: g[t["g"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: sd[(t[k], t["type"])] += 1
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
# extents of the components that touch any pad
touch = {}
for j, p in enumerate(pads):
    E, I = 14, 5
    X0, Y0, X1, Y1 = p["x0"] - E, p["y0"] - E, p["x1"] + E, p["y1"] + E
    a = np.asarray(cM[Y0:Y1, X0:X1]).copy()
    a[E + I:-(E + I), E + I:-(E + I)] = -1
    c = Counter(a.ravel().tolist()); c.pop(-1, None)
    p["side"] = side(p)
    p["touch"] = [(int(k), v) for k, v in c.most_common() if v >= 25]
    for k, _ in p["touch"]: touch.setdefault(k, None)
# bounding boxes of those components (scan in row bands to keep memory low)
want = np.array(sorted(touch), np.int64)
bb = {k: [10 ** 9, 10 ** 9, -1, -1, 0] for k in touch}
H = cM.shape[0]
for y in range(0, H, 512):
    band = np.asarray(cM[y:y + 512])
    m = np.isin(band, want)
    if not m.any(): continue
    ys, xs = np.nonzero(m); vs = band[ys, xs]
    for k in np.unique(vs):
        s = vs == k
        b = bb[int(k)]
        b[0] = min(b[0], int(xs[s].min())); b[1] = min(b[1], int(ys[s].min()) + y)
        b[2] = max(b[2], int(xs[s].max())); b[3] = max(b[3], int(ys[s].max()) + y); b[4] += int(s.sum())
out = []
for j, p in enumerate(pads):
    rows = []
    for k, v in p["touch"]:
        n = gid.get(k)
        rows.append(dict(comp=k, px=v, net=n, name=names.get(n), g=g.get(n, 0), sdp=sd.get((n, "p"), 0),
                         sdn=sd.get((n, "n"), 0), bbox=bb[k][:4], area=bb[k][4]))
    p["nets"] = rows; del p["touch"]
    out.append(p)
    s = f"{j:2d} {p['side'][:1].upper()} ({p['x']:5d},{p['y']:5d})" + (" EXTRA" if p.get("extra") else "") + \
        (" noball" if p.get("ball") is not None and p["ball"] < 0.05 else "")
    print(s)
    for r in rows:
        print(f"      comp {r['comp']:6d} px {r['px']:4d} net {r['net']} {r['name'] or ''} g {r['g']} p {r['sdp']} n {r['sdn']}  bbox {r['bbox']} area {r['area']}")
json.dump(out, open(os.path.join(work, "padnets.json"), "w"), indent=0)
