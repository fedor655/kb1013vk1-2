"""Raw side-by-side view of both layers for manual tracing.

Usage: python -I view.py <dir> x0 y0 x1 y1 zoom out.png
Left: no-metal photo, right: metal photo (already aligned), cubic upscale,
grid every 10 px with crop coordinates, transistors (T ids, n red / p blue)
and contacts (white squares) from netlist.json.
"""
import sys, os, json
import numpy as np
import cv2

d = sys.argv[1]
x0, y0, x1, y1, K = map(int, sys.argv[2:7])
out = sys.argv[7]
nl = json.load(open(os.path.join(d, "netlist.json")))
font = cv2.FONT_HERSHEY_SIMPLEX
panels = []
for name in ("nm.png", "m.png"):
    im = cv2.imread(os.path.join(d, name))[y0:y1, x0:x1]
    im = cv2.resize(im, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    for gx in range((x0 // 10 + 1) * 10, x1, 10):
        X = (gx - x0) * K
        cv2.line(im, (X, 0), (X, im.shape[0]), (90, 90, 90), 1)
        cv2.putText(im, str(gx), (X + 2, 10), font, 0.33, (255, 255, 255), 1)
    for gy in range((y0 // 10 + 1) * 10, y1, 10):
        Y = (gy - y0) * K
        cv2.line(im, (0, Y), (im.shape[1], Y), (90, 90, 90), 1)
        cv2.putText(im, str(gy), (2, Y - 2), font, 0.33, (255, 255, 255), 1)
    for t in nl["transistors"]:
        if x0 <= t["x"] < x1 and y0 <= t["y"] < y1:
            p = (int((t["x"] - x0) * K), int((t["y"] - y0) * K))
            c = (0, 0, 255) if t["type"] == "n" else (255, 120, 0)
            cv2.putText(im, f"T{t['id']}", (p[0] + 2 * K, p[1] - 2 * K), font, 0.36, c, 1)
            cv2.drawMarker(im, p, c, cv2.MARKER_CROSS, 2 * K, 1)
    for c_ in nl["contacts"]:
        if x0 <= c_["x"] < x1 and y0 <= c_["y"] < y1:
            p = (int((c_["x"] - x0) * K), int((c_["y"] - y0) * K))
            cv2.drawMarker(im, p, (255, 255, 255), cv2.MARKER_SQUARE, K, 1)
    panels.append(im)
cv2.imwrite(out, np.hstack([panels[0], np.full((panels[0].shape[0], 6, 3), 255, np.uint8), panels[1]]))
