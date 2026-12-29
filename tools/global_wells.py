"""p-well mask for the whole die (wells can be larger than any tile).

Usage: python -I global_wells.py <nometal.jpg> <out_dir>
Works at 1/2 resolution. Every p-well is enclosed by a p+ guard ring: a large
p-type diffusion loop. Each such loop is closed (small gaps) and filled.
Writes out_dir/well_half.png (filled wells), ring_half.png (the guard rings)
and wells_overview.jpg (1/8 scale, wells tinted red, rings yellow).
"""
import sys, os
import numpy as np
import cv2
from scipy import ndimage as ndi

src, out = sys.argv[1:3]
im = cv2.imread(src, cv2.IMREAD_REDUCED_COLOR_2)
lab = cv2.cvtColor(cv2.GaussianBlur(im, (3, 3), 0.6), cv2.COLOR_BGR2LAB)
L, A, B = (lab[..., i].astype(np.int16) for i in range(3))
del lab
dark = L < 100
pcls = np.full(L.shape, 5, np.uint8)
pcls[(B <= 118) & (A <= 128)] = 4
pcls[(B >= 124) & (A <= 126)] = 2
pcls[(L >= 143) & (A <= 127)] = 3
pcls[A >= 136] = 1
pcls[dark] = 0
diff = (pcls == 2) | (pcls == 4) | (pcls == 3) | ((pcls == 5) & (A <= 127))
del L, A, B, dark
reg, n = ndi.label(diff)
del diff
idx = np.arange(1, n + 1)
pcnt = ndi.sum(pcls == 4, reg, idx); ncnt = ndi.sum(pcls == 2, reg, idx)
well = np.zeros(reg.shape, bool); ring = np.zeros(reg.shape, bool)
nw = 0
for i, sl in enumerate(ndi.find_objects(reg), start=1):
    if sl is None: continue
    hh, ww = sl[0].stop - sl[0].start, sl[1].stop - sl[1].start
    if hh < 50 or ww < 50 or pcnt[i - 1] <= ncnt[i - 1]: continue
    pad = 10
    Y0, X0 = max(0, sl[0].start - pad), max(0, sl[1].start - pad)
    Y1, X1 = min(reg.shape[0], sl[0].stop + pad), min(reg.shape[1], sl[1].stop + pad)
    r = (reg[Y0:Y1, X0:X1] == i).astype(np.uint8)
    for k in (1, 3, 5, 7, 9, 11, 13, 15):
        c = cv2.morphologyEx(r, cv2.MORPH_CLOSE, np.ones((k, k), np.uint8)) if k > 1 else r
        f = ndi.binary_fill_holes(c)
        if f.sum() > 3 * c.sum(): break
    if f.sum() > 3 * c.sum():
        well[Y0:Y1, X0:X1] |= f; ring[Y0:Y1, X0:X1] |= r.astype(bool); nw += 1
print("regions", n, "wells", nw, "well area frac", round(float(well.mean()), 3))
cv2.imwrite(os.path.join(out, "well_half.png"), well.astype(np.uint8) * 255)
cv2.imwrite(os.path.join(out, "ring_half.png"), ring.astype(np.uint8) * 255)
small = cv2.resize(im, None, fx=0.25, fy=0.25, interpolation=cv2.INTER_AREA)
ws = cv2.resize(well.astype(np.uint8), (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)
rs = cv2.resize(ring.astype(np.uint8), (small.shape[1], small.shape[0]), interpolation=cv2.INTER_NEAREST).astype(bool)
small[ws] = (0.5 * small[ws] + 0.5 * np.array([0, 0, 255])).astype(np.uint8)
small[rs] = (0, 255, 255)
cv2.imwrite(os.path.join(out, "wells_overview.jpg"), small, [cv2.IMWRITE_JPEG_QUALITY, 85])
