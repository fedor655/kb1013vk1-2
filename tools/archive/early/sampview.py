"""sampview.py <work> out.png r K x,y[,label] ... : nm|m crop pairs around global points (tile cores)"""
import sys, os, json, numpy as np, cv2
work, out, r, K = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
cache = {}
def crop(L, x0, y0, x1, y1):
    img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for t in tiles:
        cx0, cy0, cx1, cy1 = t["core"]
        ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
        if ax0 >= ax1 or ay0 >= ay1: continue
        k = (t["id"], L)
        if k not in cache: cache[k] = cv2.imread(os.path.join(work, "tiles", t["id"], L + ".png"))
        im = cache[k]
        img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    return cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
cells = []
for a in sys.argv[5:]:
    p = a.split(","); x, y = int(p[0]), int(p[1]); lab = p[2] if len(p) > 2 else f"{x},{y}"
    pair = []
    for L in ("nm", "m"):
        c = crop(L, x - r, y - r, x + r + 1, y + r + 1)
        cv2.drawMarker(c, (r * K + K // 2, r * K + K // 2), (0, 0, 255), cv2.MARKER_CROSS, 10, 1)
        pair.append(np.pad(c, ((2, 2), (2, 2), (0, 0)), constant_values=255))
    row = np.hstack(pair); lb = np.full((16, row.shape[1], 3), 255, np.uint8)
    cv2.putText(lb, lab, (3, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
    cells.append(np.vstack([lb, row]))
cols = 3; rows = []
while len(cells) % cols: cells.append(np.full_like(cells[0], 255))
for i in range(0, len(cells), cols): rows.append(np.hstack(cells[i:i + cols]))
cv2.imwrite(out, np.vstack(rows))
