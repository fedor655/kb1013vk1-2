"""wellview.py <work> x0 y0 x1 y1 K out.png : no-metal photo with the extraction's p-well map tinted red and the
netlist transistors marked (n orange, p cyan)."""
import json, os, sys, numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); K = float(sys.argv[6]); out = sys.argv[7]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8); wl = np.zeros((y1 - y0, x1 - x0), np.uint8)
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ax0 >= ax1 or ay0 >= ay1: continue
    im = cv2.imread(os.path.join(work, "tiles", t["id"], "nm.png"))
    w = np.load(os.path.join(work, "tiles", t["id"], "labels.npz"))["well"]
    img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    wl[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = w[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]] > 0
ov = cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
wk = cv2.resize(wl, (ov.shape[1], ov.shape[0]), interpolation=cv2.INTER_NEAREST) > 0
edge = wk ^ cv2.erode(wk.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool)
ov[edge] = (0, 0, 255)
ov[wk] = (0.8 * ov[wk] + 0.2 * np.array([0, 0, 255])).astype(np.uint8)
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
for t in nl["transistors"]:
    x, y = t["x"], t["y"]
    if x0 <= x < x1 and y0 <= y < y1:
        c = (255, 255, 0) if t["type"] == "p" else (0, 140, 255)
        p = (int((x - x0) * K), int((y - y0) * K))
        cv2.drawMarker(ov, p, c, cv2.MARKER_TILTED_CROSS, 10, 2)
for gx in range((x0 // 50 + 1) * 50, x1, 50):
    cv2.line(ov, (int((gx - x0) * K), 0), (int((gx - x0) * K), 8 if gx % 100 else 16), (255, 255, 255), 1)
    if gx % 100 == 0: cv2.putText(ov, str(gx), (int((gx - x0) * K) + 2, 26), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
for gy in range((y0 // 50 + 1) * 50, y1, 50):
    cv2.line(ov, (0, int((gy - y0) * K)), (8 if gy % 100 else 16, int((gy - y0) * K)), (255, 255, 255), 1)
    if gy % 100 == 0: cv2.putText(ov, str(gy), (18, int((gy - y0) * K) + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
cv2.imwrite(out, ov); print(out, ov.shape)
