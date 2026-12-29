"""View any die region (global no-metal coordinates) in both layers.

Usage: python -I view_full.py <work> x0 y0 x1 y1 zoom out.png [--stack v|h] [--marks]
Takes the aligned pair from the tile that holds the region (tiles/<id>/nm.png, m.png);
grid every 10/50/100 px (by zoom) labelled with global coordinates; with --marks also
transistors (n red, p blue, ids) and contacts (white) from chip_netlist.json.
"""
import sys, os, json
import numpy as np
import cv2

work = sys.argv[1]
x0, y0, x1, y1, K = map(int, sys.argv[2:7])
out = sys.argv[7]
stack = sys.argv[sys.argv.index("--stack") + 1] if "--stack" in sys.argv else "h"
marks = "--marks" in sys.argv
pl = json.load(open(os.path.join(work, "tiles", "tiles.json")))
tile = None
for t in pl["tiles"]:
    if t["ox"] <= x0 and t["oy"] <= y0 and x1 <= t["ox"] + t["size"] and y1 <= t["oy"] + t["size"]:
        tile = t; break
if tile is None:
    sys.exit("region does not fit in one tile (max ~190 px across tile seams)")
d = os.path.join(work, "tiles", tile["id"])
lx0, ly0, lx1, ly1 = x0 - tile["ox"], y0 - tile["oy"], x1 - tile["ox"], y1 - tile["oy"]
nl = json.load(open(os.path.join(work, "chip_netlist.json"))) if marks else None
step = 10 if K >= 6 else 50 if K >= 2 else 100
font = cv2.FONT_HERSHEY_SIMPLEX
panels = []
for name in ("nm.png", "m.png"):
    im = cv2.imread(os.path.join(d, name))[ly0:ly1, lx0:lx1]
    im = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC if K > 1 else cv2.INTER_AREA)
    for gx in range((x0 // step + 1) * step, x1, step):
        X = (gx - x0) * K; cv2.line(im, (X, 0), (X, im.shape[0]), (0, 200, 200), 1)
        cv2.putText(im, str(gx), (X + 2, 10), font, 0.33, (0, 255, 255), 1)
    for gy in range((y0 // step + 1) * step, y1, step):
        Y = (gy - y0) * K; cv2.line(im, (0, Y), (im.shape[1], Y), (0, 200, 200), 1)
        cv2.putText(im, str(gy), (2, Y - 2), font, 0.33, (0, 255, 255), 1)
    if nl:
        for t in nl["transistors"]:
            if x0 <= t["x"] < x1 and y0 <= t["y"] < y1:
                p = (int((t["x"] - x0) * K), int((t["y"] - y0) * K))
                c = (0, 0, 255) if t["type"] == "n" else (255, 120, 0)
                cv2.drawMarker(im, p, c, cv2.MARKER_CROSS, max(6, 2 * K), 1)
                if K >= 4: cv2.putText(im, str(t["id"]), (p[0] + 3, p[1] - 3), font, 0.33, c, 1)
        for c_ in nl["contacts"]:
            if x0 <= c_["x"] < x1 and y0 <= c_["y"] < y1:
                p = (int((c_["x"] - x0) * K), int((c_["y"] - y0) * K))
                cv2.drawMarker(im, p, (255, 255, 255), cv2.MARKER_SQUARE, max(4, K), 1)
    panels.append(im)
sep = np.full((6, panels[0].shape[1], 3), 255, np.uint8) if stack == "v" else np.full((panels[0].shape[0], 6, 3), 255, np.uint8)
cv2.imwrite(out, (np.vstack if stack == "v" else np.hstack)([panels[0], sep, panels[1]]))
print(tile["id"])
