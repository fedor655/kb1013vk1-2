"""trlab.py <work> <netlist> x0 y0 x1 y1 zoom out [layer=nm|m|both]: raw photo(s) with every transistor of the
netlist marked and labelled 'g<gate> s<s>/d<d>' (p white, n yellow), grid every 10 px (labels every 50)."""
import sys, os, json
import numpy as np, cv2
a = sys.argv[1:]; work = a[0]; nl = json.load(open(a[1])); x0, y0, x1, y1 = map(int, a[2:6]); Z = float(a[6]); out = a[7]
opt = dict(v.split("=", 1) for v in a[8:] if "=" in v)
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
nm_ = lambda n: names.get(n, str(n))
srcs = {"nm": os.path.join(work, "full", "nm.npy"), "m": os.path.join(work, "gm.npy")}
lays = ["nm", "m"] if opt.get("layer", "both") == "both" else [opt["layer"]]
ims = []
for L in lays:
    arr = np.load(srcs[L], mmap_mode="r")
    im = cv2.resize(np.ascontiguousarray(arr[y0:y1, x0:x1]), None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)
    for gx in range((x0 // 10 + 1) * 10, x1, 10):
        X = int((gx - x0) * Z); cv2.line(im, (X, 0), (X, 3 if gx % 50 else 9), (0, 0, 255), 1)
        if gx % 50 == 0: cv2.putText(im, str(gx), (X + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1)
    for gy in range((y0 // 10 + 1) * 10, y1, 10):
        Y = int((gy - y0) * Z); cv2.line(im, (0, Y), (3 if gy % 50 else 9, Y), (0, 0, 255), 1)
        if gy % 50 == 0: cv2.putText(im, str(gy), (2, Y - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.38, (0, 0, 255), 1)
    for t in nl["transistors"]:
        if x0 <= t["x"] < x1 and y0 <= t["y"] < y1:
            p = (int((t["x"] - x0) * Z), int((t["y"] - y0) * Z)); c = (255, 255, 255) if t["type"] == "p" else (0, 255, 255)
            cv2.drawMarker(im, p, c, cv2.MARKER_TILTED_CROSS, 10, 2)
            lab = f"{t['type']}{nm_(t['g'])}:{nm_(t['s'])}/{nm_(t['d'])}"
            cv2.putText(im, lab, (p[0] + 5, p[1] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.36, (0, 0, 0), 3)
            cv2.putText(im, lab, (p[0] + 5, p[1] - 4), cv2.FONT_HERSHEY_SIMPLEX, 0.36, c, 1)
    ims.append(im)
st = opt.get("stack", "v" if (x1 - x0) > (y1 - y0) else "h")
cv2.imwrite(out, np.vstack(ims) if st == "v" else np.hstack(ims)); print(out, ims[0].shape)
