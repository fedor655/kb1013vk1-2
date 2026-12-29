"""rawgrid.py <work> layer(nm|m) gx0 gy0 gx1 gy1 K out [lx0 ly0] [step]
raw crop of the stitched tiles at global coords, grid labelled in local coords (lx0,ly0 = local of gx0,gy0)"""
import sys, os, json, numpy as np, cv2
work, layer = sys.argv[1], sys.argv[2]
gx0, gy0, gx1, gy1, K = map(int, sys.argv[3:8]); out = sys.argv[8]
lx0 = int(sys.argv[9]) if len(sys.argv) > 9 else gx0; ly0 = int(sys.argv[10]) if len(sys.argv) > 10 else gy0
step = int(sys.argv[11]) if len(sys.argv) > 11 else 10
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
t = next(t for t in tiles if t["ox"] <= gx0 and t["oy"] <= gy0 and gx1 <= t["ox"] + t["size"] and gy1 <= t["oy"] + t["size"])
img = cv2.imread(os.path.join(work, "tiles", t["id"], layer + ".png"))[gy0 - t["oy"]:gy1 - t["oy"], gx0 - t["ox"]:gx1 - t["ox"]]
c = cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
H, W = c.shape[:2]; pad = 28
o = np.full((H + pad, W + pad, 3), 255, np.uint8); o[pad:, pad:] = c
w, h = gx1 - gx0, gy1 - gy0
for lx in range(lx0, lx0 + w + 1):
    if lx % step: continue
    X = pad + (lx - lx0) * K; col = (0, 0, 255) if lx % (2 * step) == 0 else (0, 160, 255)
    cv2.line(o, (X, pad), (X, pad + H), col, 1)
    if lx % (2 * step) == 0: cv2.putText(o, str(lx), (X - 10, 18), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 0), 1)
for ly in range(ly0, ly0 + h + 1):
    if ly % step: continue
    Y = pad + (ly - ly0) * K; col = (0, 0, 255) if ly % (2 * step) == 0 else (0, 160, 255)
    cv2.line(o, (pad, Y), (pad + W, Y), col, 1)
    if ly % (2 * step) == 0: cv2.putText(o, str(ly), (1, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.35, (0, 0, 0), 1)
cv2.imwrite(out, o); print(t["id"], o.shape)
