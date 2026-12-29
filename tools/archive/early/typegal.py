"""typegal.py <work> <out.png> K R x,y[,label] ... : no-metal crops (+-R px, scale K) with the netlist transistors marked
(n orange, p cyan; the one nearest the point circled), five per row."""
import sys, os, json
import numpy as np, cv2
work, out = sys.argv[1], sys.argv[2]; K, R = int(sys.argv[3]), int(sys.argv[4])
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
T = json.load(open(os.path.join(work, "chip_netlist.json")))["transistors"]
cache = {}
def crop(x0, y0, x1, y1):
    img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for t in tiles:
        cx0, cy0, cx1, cy1 = t["core"]
        ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
        if ax0 >= ax1 or ay0 >= ay1: continue
        if t["id"] not in cache:
            if len(cache) > 4: cache.clear()
            cache[t["id"]] = cv2.imread(os.path.join(work, "tiles", t["id"], "nm.png"))
        im = cache[t["id"]]
        img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    return cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
cells = []
for a in sys.argv[5:]:
    p = a.split(","); x, y = float(p[0]), float(p[1]); lab = p[2] if len(p) > 2 else f"{x:.0f},{y:.0f}"
    xi, yi = int(round(x)), int(round(y))
    im = crop(xi - R, yi - R, xi + R, yi + R)
    best = min(T, key=lambda q: (q["x"] - x) ** 2 + (q["y"] - y) ** 2)
    for q in T:
        if abs(q["x"] - xi) < R and abs(q["y"] - yi) < R:
            c = (255, 255, 0) if q["type"] == "p" else (0, 140, 255)
            pp = (int((q["x"] - xi + R) * K), int((q["y"] - yi + R) * K))
            cv2.drawMarker(im, pp, c, cv2.MARKER_TILTED_CROSS, 12, 2)
            if q is best: cv2.circle(im, pp, 11, (0, 0, 255), 1)
    cv2.putText(im, lab, (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 255), 1)
    cells.append(im)
w = 2 * R * K; rows = []
for i in range(0, len(cells), 5):
    row = cells[i:i + 5] + [np.zeros((w, w, 3), np.uint8)] * (5 - len(cells[i:i + 5]))
    rows.append(np.hstack([np.pad(c, ((2, 2), (2, 2), (0, 0)), constant_values=255) for c in row]))
cv2.imwrite(out, np.vstack(rows)); print(out)
