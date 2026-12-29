"""linkgal.py <work> <out.png> K R x,y[,label] ... : for each point the diffusion (nm) and metal (m) photo crops
(+-R px, scaled K) side by side, a cross at the point; two points per row."""
import sys, os, json
import numpy as np, cv2
work, out = sys.argv[1], sys.argv[2]; K, R = int(sys.argv[3]), int(sys.argv[4])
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
        im = crop(L, x - R, y - R, x + R, y + R)
        c = R * K
        cv2.line(im, (c - 8, c), (c + 8, c), (0, 0, 255), 1); cv2.line(im, (c, c - 8), (c, c + 8), (0, 0, 255), 1)
        for g in range(-R + (10 - (x - R) % 10) % 10, R, 10):     # ticks every 10 px
            cv2.line(im, ((g + R) * K, 0), ((g + R) * K, 4), (0, 0, 255), 1)
        for g in range(-R + (10 - (y - R) % 10) % 10, R, 10):
            cv2.line(im, (0, (g + R) * K), (4, (g + R) * K), (0, 0, 255), 1)
        pair.append(im)
    cell = np.hstack([pair[0], np.full((pair[0].shape[0], 4, 3), 255, np.uint8), pair[1]])
    cv2.putText(cell, lab, (6, 16), cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 0, 255), 1)
    cells.append(cell)
while len(cells) % 2: cells.append(np.zeros_like(cells[0]))
rows = [np.hstack([cells[i], np.full((cells[i].shape[0], 10, 3), 255, np.uint8), cells[i + 1]]) for i in range(0, len(cells), 2)]
img = np.vstack([np.vstack([r, np.full((6, r.shape[1], 3), 255, np.uint8)]) for r in rows])
cv2.imwrite(out, img); print(out, img.shape)
