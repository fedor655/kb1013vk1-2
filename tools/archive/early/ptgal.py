"""ptgal.py <work> <out.png> half K x,y[,label] ... : nm | m crops around points, a cross at each point, 4 per row."""
import sys, os
import numpy as np, cv2
work, out, hw, K = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
import json
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
def compose(L, x0, y0, x1, y1):
    img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for t in tiles:
        cx0, cy0, cx1, cy1 = t["core"]
        ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
        if ax0 >= ax1 or ay0 >= ay1: continue
        im = cv2.imread(os.path.join(work, "tiles", t["id"], L + ".png"))
        img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    return img
cells = []
for a in sys.argv[5:]:
    p = a.split(","); x, y = int(float(p[0])), int(float(p[1])); lab = p[2] if len(p) > 2 else f"{x},{y}"
    pair = []
    for L in ("nm", "m"):
        im = cv2.resize(compose(L, x - hw, y - hw, x + hw, y + hw), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
        c = hw * K
        cv2.drawMarker(im, (c, c), (0, 0, 255), cv2.MARKER_CROSS, 12, 1)
        pair.append(im)
    cell = np.hstack([pair[0], np.full((pair[0].shape[0], 2, 3), 255, np.uint8), pair[1]])
    cv2.putText(cell, lab, (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 2)
    cv2.putText(cell, lab, (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 1)
    cells.append(cv2.copyMakeBorder(cell, 2, 2, 2, 2, cv2.BORDER_CONSTANT, value=(255, 255, 255)))
while len(cells) % 4: cells.append(np.full_like(cells[0], 255))
rows = [np.hstack(cells[k:k + 4]) for k in range(0, len(cells), 4)]
cv2.imwrite(out, np.vstack(rows)); print(out)
