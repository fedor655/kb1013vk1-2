"""Render a zoomed, labelled view of the extracted nets for manual review.

Usage: python -I render_nets.py <dir> x0 y0 x1 y1 zoom out.png
Left: no-metal photo, right: metal photo; both with net-coloured diffusion
(filled, left) and metal (outlined, right), net ids written on the regions,
transistors marked n=red / p=blue with their ids, contacts as white squares.
"""
import sys, os, json
import numpy as np
import cv2
from scipy import ndimage as ndi

d = sys.argv[1]
x0, y0, x1, y1, K = map(int, sys.argv[2:7])
out = sys.argv[7]
nl = json.load(open(os.path.join(d, "netlist.json")))
lbl = np.load(os.path.join(d, "labels.npz"))
reg, mreg = lbl["reg"], lbl["mreg"]
nm = cv2.imread(os.path.join(d, "nm.png")); mt = cv2.imread(os.path.join(d, "m.png"))
rng = np.random.default_rng(11)
pal = {}
def col(n):
    if n not in pal: pal[n] = tuple(int(c) for c in rng.integers(70, 255, 3))
    return pal[n]
dnet, mnet = {}, {}
for n, v in nl["nets"].items():
    for r in v["diff"]: dnet[r] = int(n)
    for j in v["metal"]: mnet[j] = int(n)

def zoom(im): return cv2.resize(im[y0:y1, x0:x1], None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
A = (zoom(nm).astype(np.float32) * 0.55).astype(np.uint8)
Bm = (zoom(mt).astype(np.float32) * 0.55).astype(np.uint8)
R = zoom(reg); M = zoom(mreg)
for r in np.unique(R):
    if r == 0 or r not in dnet: continue
    A[R == r] = (0.5 * A[R == r] + 0.5 * np.array(col(dnet[r]))).astype(np.uint8)
for j in np.unique(M):
    if j == 0: continue
    msk = (M == j).astype(np.uint8)
    cn, _ = cv2.findContours(msk, cv2.RETR_LIST, cv2.CHAIN_APPROX_NONE)
    c = col(mnet[j]) if j in mnet else (120, 120, 120)
    cv2.drawContours(Bm, cn, -1, c, 2)
font = cv2.FONT_HERSHEY_SIMPLEX
# labels at region centroids
for r in np.unique(R):
    if r == 0 or r not in dnet: continue
    ys, xs = np.nonzero(R == r)
    if len(xs) < 30: continue
    cv2.putText(A, str(dnet[r]), (int(xs.mean()) - 6, int(ys.mean()) + 4), font, 0.38, (255, 255, 255), 1)
for j in np.unique(M):
    if j == 0 or j not in mnet: continue
    ys, xs = np.nonzero(M == j)
    if len(xs) < 40: continue
    i = len(xs) // 2
    cv2.putText(Bm, str(mnet[j]), (int(xs[i]) - 6, int(ys[i]) + 4), font, 0.38, (255, 255, 255), 1)
for t in nl["transistors"]:
    if not (x0 <= t["x"] < x1 and y0 <= t["y"] < y1): continue
    p = (int((t["x"] - x0) * K), int((t["y"] - y0) * K))
    c = (0, 0, 255) if t["type"] == "n" else (255, 120, 0) if t["type"] == "p" else (0, 255, 255)
    for im in (A, Bm):
        cv2.circle(im, p, 3 * K, c, 2)
        cv2.putText(im, f"T{t['id']}", (p[0] + 3 * K, p[1] - 2 * K), font, 0.38, c, 1)
for c_ in nl["contacts"]:
    if not (x0 <= c_["x"] < x1 and y0 <= c_["y"] < y1): continue
    p = (int((c_["x"] - x0) * K), int((c_["y"] - y0) * K))
    for im in (A, Bm):
        cv2.rectangle(im, (p[0] - 2 * K, p[1] - 2 * K), (p[0] + 2 * K, p[1] + 2 * K), (255, 255, 255), 1)
cv2.imwrite(out, np.hstack([A, np.full((A.shape[0], 6, 3), 255, np.uint8), Bm]))
