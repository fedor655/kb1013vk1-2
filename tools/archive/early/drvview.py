"""drvview.py <work> x0 y0 x1 y1 K out.png : metal photo with the extracted metal coloured by net kind
(green = net has a source/drain or a name, red = gate-only net, blue = no transistor at all) and the
transistors marked (white box = gate driven, red box = gate undriven; tick = S/D side). Global coords."""
import sys, os, json, pickle
from collections import Counter, defaultdict
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1, K = map(int, sys.argv[2:7]); out = sys.argv[7]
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
mnet = defaultdict(dict)
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[1] == "M":
        n = gid.get(int(comp[i]))
        if n is not None: mnet[k[0]][int(k[2])] = n
W, H = x1 - x0, y1 - y0
photo = np.zeros((H, W, 3), np.uint8); NI = np.full((H, W), -1, np.int64)
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ax0 >= ax1 or ay0 >= ay1: continue
    ox, oy = t["ox"], t["oy"]
    m = cv2.imread(os.path.join(work, "tiles", t["id"], "m.png"))
    photo[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = m[ay0 - oy:ay1 - oy, ax0 - ox:ax1 - ox]
    sm = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))["smreg"][ay0 - oy:ay1 - oy, ax0 - ox:ax1 - ox]
    lut = np.full(int(sm.max()) + 1, -1, np.int64)
    for lab, n in mnet[t["id"]].items():
        if lab < len(lut): lut[lab] = n
    NI[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = np.where(sm > 0, lut[sm], -1)
img = (photo.astype(np.float32) * 0.55).astype(np.uint8)
kind = np.zeros(NI.shape, np.uint8)   # 1 driven, 2 gate-only, 3 none
for n in np.unique(NI):
    if n < 0: continue
    sel = NI == n
    kind[sel] = 1 if (sds.get(n) or n in named) else (2 if gates.get(n) else 3)
col = {1: (60, 200, 60), 2: (40, 40, 230), 3: (220, 120, 40)}
for k, c in col.items():
    sel = kind == k
    img[sel] = (0.45 * img[sel] + 0.55 * np.array(c)).astype(np.uint8)
img = cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
# piece borders
edge = np.zeros(NI.shape, bool)
edge[:, 1:] |= NI[:, 1:] != NI[:, :-1]; edge[1:, :] |= NI[1:, :] != NI[:-1, :]
edge = cv2.resize(edge.astype(np.uint8), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST).astype(bool)
img[edge] = (20, 20, 20)
for t in T:
    if not (x0 <= t["x"] < x1 and y0 <= t["y"] < y1): continue
    X, Y = int((t["x"] - x0) * K), int((t["y"] - y0) * K)
    drv = t["g"] is not None and (sds.get(t["g"]) or t["g"] in named)
    c = (255, 255, 255) if drv else (0, 0, 255)
    cv2.rectangle(img, (X - 2 * K, Y - 2 * K), (X + 2 * K, Y + 2 * K), c, 1)
    if t["orient"] == "v": cv2.line(img, (X, Y - 4 * K), (X, Y + 4 * K), (0, 255, 255), 1)
    else: cv2.line(img, (X - 4 * K, Y), (X + 4 * K, Y), (0, 255, 255), 1)
cv2.imwrite(out, img); print(out, img.shape)
