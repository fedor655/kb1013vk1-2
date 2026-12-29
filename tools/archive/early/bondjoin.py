"""bondjoin.py <work> [reach] : for every bond pad of padnets.json the opening mask (pink | gold, closed, the
component under the pad box) and the metal components within `reach` px of it (the pad's frame: the same
aluminium square, seen outside the passivation opening). Writes bondjoin.json: pad -> opening box, comps."""
import sys, os, json
from collections import Counter
import numpy as np, cv2
from scipy import ndimage as ndi
work = sys.argv[1]; reach = int(sys.argv[2]) if len(sys.argv) > 2 else 5
pink_only = len(sys.argv) > 3 and sys.argv[3] == "pink"
outname = sys.argv[4] if len(sys.argv) > 4 else "bondjoin.json"
pads = json.load(open(os.path.join(work, "padnets.json")))
gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
cM = np.load(os.path.join(work, "gcompM.npy"), mmap_mode="r")
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
g, sd = Counter(), Counter()
for t in nl["transistors"]:
    if t["g"] is not None: g[t["g"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: sd[(t[k], t["type"])] += 1
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
res = []
for j, p in enumerate(pads):
    M = 40
    X0, Y0, X1, Y1 = p["x0"] - M, p["y0"] - M, p["x1"] + M, p["y1"] + M
    a = np.ascontiguousarray(gm[Y0:Y1, X0:X1])
    lab = cv2.cvtColor(a, cv2.COLOR_BGR2LAB)
    op = ((lab[..., 1] >= 134) & (lab[..., 0] >= 95)) if pink_only else (((lab[..., 1] >= 134) & (lab[..., 0] >= 95)) | (lab[..., 2] >= 140))
    op = op.astype(np.uint8)
    bx = np.zeros(op.shape, np.uint8); bx[M - 12:-(M - 12), M - 12:-(M - 12)] = 1
    op &= bx
    op = cv2.morphologyEx(op, cv2.MORPH_CLOSE, np.ones((7, 7), np.uint8))
    l, n = ndi.label(op)
    inbox = np.zeros(op.shape, bool); inbox[M:-M, M:-M] = True
    cnt = Counter(l[inbox & (l > 0)].ravel().tolist())
    keep = [k for k, v in cnt.items() if v >= 400]
    o = np.isin(l, keep)
    o = ndi.binary_fill_holes(cv2.morphologyEx(o.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((25, 25), np.uint8)).astype(bool))
    ring = cv2.dilate(o.astype(np.uint8), cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * reach + 1, 2 * reach + 1))).astype(bool)
    c = np.asarray(cM[Y0:Y1, X0:X1])
    cc = Counter(c[ring & (c >= 0)].ravel().tolist())
    comps = [(int(k), v) for k, v in cc.most_common() if v >= 8]
    ys, xs = np.nonzero(o)
    box = [int(xs.min()) + X0, int(ys.min()) + Y0, int(xs.max()) + X0, int(ys.max()) + Y0] if len(xs) else None
    rows = [dict(comp=k, px=v, net=gid.get(k), name=names.get(gid.get(k)), g=g.get(gid.get(k), 0),
                 sdp=sd.get((gid.get(k), "p"), 0), sdn=sd.get((gid.get(k), "n"), 0)) for k, v in comps]
    res.append(dict(j=j, x=p["x"], y=p["y"], side=p["side"], open_box=box, open_px=int(o.sum()), comps=rows))
    nets = sorted({r["net"] for r in rows if r["net"] is not None})
    print(f"{j:2d} {p['side'][:1].upper()} ({p['x']},{p['y']}) open {box} {int(o.sum())}px  nets {nets}")
    for r in rows:
        print(f"      c{r['comp']} px {r['px']} net {r['net']} {r['name'] or ''} g {r['g']} p {r['sdp']} n {r['sdn']}")
json.dump(res, open(os.path.join(work, outname), "w"), indent=0)
