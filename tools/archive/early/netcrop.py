"""netcrop.py <work> x0 y0 x1 y1 zoom out net:color ... : no-metal | metal crops with the given nets tinted
(diffusion nets on the no-metal half, metal nets on the metal half), transistors marked (white p, yellow n),
grid every 50 px. color: r g b y m c o w (or any of them)."""
import sys, os, json
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); Z = float(sys.argv[6]); outp = sys.argv[7]
C = dict(r=(0, 0, 255), g=(0, 255, 0), b=(255, 80, 0), y=(0, 255, 255), m=(255, 0, 255), c=(255, 255, 0), o=(0, 165, 255), w=(255, 255, 255))
nets = []
for a in sys.argv[8:]:
    n, c = a.split(":"); nets.append((int(n), C[c]))
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
gM = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
a = np.ascontiguousarray(nm[y0:y1, x0:x1]).copy(); b = np.ascontiguousarray(gm[y0:y1, x0:x1]).copy()
m = np.asarray(gM[y0:y1, x0:x1]); d = np.asarray(gD[y0:y1, x0:x1])
oa, ob = a.copy(), b.copy()
for n, c in nets: oa[d == n] = c; ob[m == n] = c
a = cv2.addWeighted(a, 0.55, oa, 0.45, 0); b = cv2.addWeighted(b, 0.55, ob, 0.45, 0)
nl = json.load(open(os.environ.get("NETLIST") or os.path.join(work, "chip_netlist.json")))
a = cv2.resize(a, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC); b = cv2.resize(b, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
for t in nl["transistors"]:
    if x0 <= t["x"] < x1 and y0 <= t["y"] < y1:
        for im in (a, b):
            cv2.drawMarker(im, (int((t["x"] - x0) * Z), int((t["y"] - y0) * Z)), (255, 255, 255) if t["type"] == "p" else (0, 255, 255), cv2.MARKER_TILTED_CROSS, 8, 1)
im = np.hstack([a, b]); W = a.shape[1]
for gx in range((x0 // 50 + 1) * 50, x1, 50):
    for off in (0, W):
        X = int((gx - x0) * Z) + off
        cv2.line(im, (X, 0), (X, 5 if gx % 100 else 10), (0, 0, 255), 1)
        if gx % 100 == 0: cv2.putText(im, str(gx), (X + 2, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
for gy in range((y0 // 50 + 1) * 50, y1, 50):
    Y = int((gy - y0) * Z)
    cv2.line(im, (0, Y), (5 if gy % 100 else 10, Y), (0, 0, 255), 1)
    if gy % 100 == 0: cv2.putText(im, str(gy), (12, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
cv2.imwrite(outp, im); print(outp, im.shape)
