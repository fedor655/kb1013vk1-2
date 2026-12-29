"""piececrop.py <work> x0 y0 x1 y1 zoom out net [net2 ...]: metal photo with every connected metal piece of the given
nets in its own colour (top) and the no-metal photo with their diffusion in red (bottom); transistors of the netlist
marked (white p, yellow n) with a short label; grid every 20 px."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
a = sys.argv[1:]; work = a[0]; x0, y0, x1, y1 = map(int, a[1:5]); Z = float(a[5]); out = a[6]; nets = [int(v) for v in a[7:]]
gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r"); nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); D = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
b = np.ascontiguousarray(gm[y0:y1, x0:x1]).copy(); c = np.ascontiguousarray(nm[y0:y1, x0:x1]).copy()
m = np.isin(np.asarray(M[y0:y1, x0:x1]), nets); d = np.isin(np.asarray(D[y0:y1, x0:x1]), nets)
lab, k = ndi.label(m, np.ones((3, 3)))
cols = [(0, 255, 255), (255, 0, 255), (0, 255, 0), (255, 128, 0), (0, 128, 255), (255, 255, 0), (128, 0, 255), (0, 0, 255), (255, 0, 0), (128, 255, 128)]
ob = b.copy()
for i in range(1, k + 1): ob[lab == i] = cols[(i - 1) % len(cols)]
oc = c.copy(); oc[d] = (0, 0, 255)
b = cv2.addWeighted(b, 0.55, ob, 0.45, 0); c = cv2.addWeighted(c, 0.6, oc, 0.4, 0)
b = cv2.resize(b, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC); c = cv2.resize(c, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
nl = json.load(open(os.environ.get("NETLIST") or os.path.join(work, "chip_netlist.json")))
for t in nl["transistors"]:
    if x0 <= t["x"] < x1 and y0 <= t["y"] < y1:
        for im in (b, c):
            p = (int((t["x"] - x0) * Z), int((t["y"] - y0) * Z))
            cv2.drawMarker(im, p, (255, 255, 255) if t["type"] == "p" else (0, 255, 255), cv2.MARKER_TILTED_CROSS, 8, 1)
for im in (b, c):
    for gx in range((x0 // 20 + 1) * 20, x1, 20):
        X = int((gx - x0) * Z); cv2.line(im, (X, 0), (X, 4 if gx % 100 else 10), (0, 0, 255), 1)
        if gx % 100 == 0: cv2.putText(im, str(gx), (X + 2, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    for gy in range((y0 // 20 + 1) * 20, y1, 20):
        Y = int((gy - y0) * Z); cv2.line(im, (0, Y), (4 if gy % 100 else 10, Y), (0, 0, 255), 1)
        if gy % 100 == 0: cv2.putText(im, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
cv2.imwrite(out, np.vstack([b, c]) if b.shape[1] > b.shape[0] else np.hstack([b, c])); print(out, b.shape)
