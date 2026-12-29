"""box.py out.png zoom x0 y0 x1 y1 [nl=chip_netlist.json] [m=1] : one box, silicon with strips, nets, devices; with m=1 the metal photo below it"""
import sys, json, numpy as np, cv2, collections
a = [v for v in sys.argv[1:] if "=" not in v]; o = dict(v.split("=") for v in sys.argv[1:] if "=" in v); out, z = a[0], float(a[1]); x0, y0, x1, y1 = map(int, a[2:6]); nl = json.load(open(o.get("nl", "chip_netlist.json"))); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
sil, met = np.load("full/nm.npy", mmap_mode="r"), np.load("gm.npy", mmap_mode="r"); st = np.load("strips.npy", mmap_mode="r"); gD, gM = np.load("gnetD.npy", mmap_mode="r"), np.load("gnetM.npy", mmap_mode="r"); ims = []
def lab(im, g, x0, y0, col, mn):
    n, l, s, c = cv2.connectedComponentsWithStats((g >= 0).astype(np.uint8), connectivity=4)
    for v in np.unique(g[g >= 0]).tolist():
        m = (g == v).astype(np.uint8); n, l, s, c = cv2.connectedComponentsWithStats(m, connectivity=8)
        for i in range(1, n):
            if s[i, 4] < mn: continue
            ys, xs = np.nonzero(l == i); step = max(1, (s[i, 2] if s[i, 2] > s[i, 3] else s[i, 3]) // int(420 / z) + 1)
            for k in range(step): j = int(len(xs) * (k + .5) / step); q = np.argsort(xs if s[i, 2] > s[i, 3] else ys)[j]; cv2.putText(im, nm.get(v, str(v)), (int((xs[q]) * z) - 8, int((ys[q]) * z) + 4), cv2.FONT_HERSHEY_SIMPLEX, .36, (0, 0, 0), 2, cv2.LINE_AA); cv2.putText(im, nm.get(v, str(v)), (int((xs[q]) * z) - 8, int((ys[q]) * z) + 4), cv2.FONT_HERSHEY_SIMPLEX, .36, col, 1, cv2.LINE_AA)
s = cv2.resize(np.ascontiguousarray(sil[y0:y1, x0:x1]), None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC); lab(s, np.asarray(gD[y0:y1, x0:x1]).astype(int), x0, y0, (0, 255, 255), 25); ims.append(s)
if o.get("m", "1") == "1": m = cv2.resize(np.ascontiguousarray(met[y0:y1, x0:x1]), None, fx=z, fy=z, interpolation=cv2.INTER_CUBIC); lab(m, np.asarray(gM[y0:y1, x0:x1]).astype(int), x0, y0, (255, 0, 160), 60); ims.append(m)
for t in T:
    if x0 <= t["x"] < x1 and y0 <= t["y"] < y1:
        for im in ims: cv2.circle(im, (int((t["x"] - x0 + .5) * z), int((t["y"] - y0 + .5) * z)), 3, (0, 0, 255) if t["type"] == "n" else (255, 0, 0), -1)
im = np.vstack(ims); 
for x in range((x0 // 50 + 1) * 50, x1, 50): cv2.putText(im, str(x), (int((x - x0) * z), 10), cv2.FONT_HERSHEY_SIMPLEX, .35, (0, 0, 0), 1)
for y in range((y0 // 20 + 1) * 20, y1, 20): cv2.putText(im, str(y), (0, int((y - y0) * z) + 4), cv2.FONT_HERSHEY_SIMPLEX, .35, (0, 0, 0), 1)
cv2.imwrite(out, im); print(im.shape)
