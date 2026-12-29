"""gcrop.py <work> nm|m x0 y0 x1 y1 K out [gridstep] : crop composed from tile cores (any size)"""
import sys, os, json
import numpy as np, cv2
work, L = sys.argv[1], sys.argv[2]; x0, y0, x1, y1, K = map(int, sys.argv[3:8]); out = sys.argv[8]
gs = int(sys.argv[9]) if len(sys.argv) > 9 else 0
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ax0 >= ax1 or ay0 >= ay1: continue
    im = cv2.imread(os.path.join(work, "tiles", t["id"], L + ".png"))
    img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
if K != 1: img = cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
if gs:
    for x in range((x0 // gs + 1) * gs, x1, gs):
        cv2.line(img, ((x - x0) * K, 0), ((x - x0) * K, img.shape[0]), (0, 0, 255), 1)
        cv2.putText(img, str(x), ((x - x0) * K + 2, 10), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
    for y in range((y0 // gs + 1) * gs, y1, gs):
        cv2.line(img, (0, (y - y0) * K), (img.shape[1], (y - y0) * K), (0, 0, 255), 1)
        cv2.putText(img, str(y), (2, (y - y0) * K - 2), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 255), 1)
cv2.imwrite(out, img); print(out, img.shape)
