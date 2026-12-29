"""bondpads.py <work> [out.json] : bond pads = big squarish metal blobs near the die edge (from the metal photo:
pink A >= 134 squares with the gold ball, 110..260 px across, fill >= 0.6), with the net of the extracted metal there"""
import sys, os, json, pickle
from collections import Counter
import numpy as np, cv2
from scipy import ndimage as ndi
work = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(work, "bondpads.json")
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
mnet = {}
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[1] == "M" and isinstance(k[0], str):
        n = gid.get(int(comp[i]))
        if n is not None: mnet[(k[0], int(k[2]))] = n
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
g, sd = Counter(), Counter(); ty = {}
for t in nl["transistors"]:
    if t["g"] is not None: g[t["g"]] += 1
    for k in ("s", "d"):
        if t[k] is not None: sd[(t[k], t["type"])] += 1
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
DIE = (850, 400, 9600, 7400); EDGE = 700
pads = []
for t in tiles:
    c = t["core"]
    if not (c[0] < DIE[0] + EDGE or c[1] < DIE[1] + EDGE or c[2] > DIE[2] - EDGE or c[3] > DIE[3] - EDGE): continue
    d = os.path.join(work, "tiles", t["id"])
    m = cv2.imread(os.path.join(d, "m.png")); lab3 = cv2.cvtColor(m, cv2.COLOR_BGR2LAB).astype(np.int16)
    # bond pads: pink (A >= 134) squares ~180 px with a gold ball (B >= 140) in the middle
    br = (((lab3[..., 1] >= 134) & (lab3[..., 0] >= 95)) | (lab3[..., 2] >= 140)).astype(np.uint8)
    br = cv2.morphologyEx(br, cv2.MORPH_CLOSE, np.ones((15, 15), np.uint8))
    br = cv2.morphologyEx(br, cv2.MORPH_OPEN, np.ones((25, 25), np.uint8))
    lab, n = ndi.label(br)
    sm = np.load(os.path.join(d, "sub.npz"))["smreg"]
    for i, sl in enumerate(ndi.find_objects(lab), start=1):
        h, w = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
        if not (110 <= h <= 260 and 110 <= w <= 260) or max(h, w) > 1.6 * min(h, w): continue
        mk = lab[sl] == i
        if mk.sum() < 0.6 * h * w: continue
        cx, cy = (sl[1].start + sl[1].stop) / 2 + t["ox"], (sl[0].start + sl[0].stop) / 2 + t["oy"]
        if not (c[0] <= cx < c[2] and c[1] <= cy < c[3]): continue
        Y0, Y1 = max(0, sl[0].start - 20), sl[0].stop + 20; X0, X1 = max(0, sl[1].start - 20), sl[1].stop + 20
        labs = Counter(sm[Y0:Y1, X0:X1].ravel().tolist()); labs.pop(0, None)
        nets = Counter()
        for k, c_ in labs.items():
            n_ = mnet.get((t["id"], int(k)))
            if n_ is not None: nets[n_] += c_
        net = nets.most_common(1)[0][0] if nets else None
        pads.append(dict(x=round(cx), y=round(cy), w=w, h=h, tile=t["id"], net=net, name=names.get(net),
                         others=[n_ for n_, _ in nets.most_common(4)[1:]],
                         g=g.get(net, 0), sdp=sd.get((net, "p"), 0), sdn=sd.get((net, "n"), 0)))
# order around the die: top (left->right), right (top->bottom), bottom (right->left), left (bottom->top)
def ang(p):
    import math
    return math.atan2(p["y"] - (DIE[1] + DIE[3]) / 2, p["x"] - (DIE[0] + DIE[2]) / 2)
pads.sort(key=ang)
json.dump(pads, open(outp, "w"), indent=0)
print(len(pads), "pads")
for k, p in enumerate(pads):
    print(f"{k:2d} ({p['x']:5d},{p['y']:5d}) {p['w']}x{p['h']} net {p['net']} {p['name'] or ''} g {p['g']} sd p{p['sdp']} n{p['sdn']}  also {p['others']}")
