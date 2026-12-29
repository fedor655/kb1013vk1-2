"""labband.py <work> x,y,dir,half[,label] ... : Lab of a band (gate stripe or metal trace) vs the diffusion beside it.
dir = h: the band runs horizontally (profile across it along y); v: band vertical (profile along x).
half = half-length of the band sampled along it (px).  Band: centre row(s) +-1 at the darkest-L offset within +-3;
reference: rows at +-6..+10 from the band centre.  Prints dL, da, db (OpenCV Lab, a/b offset 128)."""
import sys, os
import numpy as np, cv2
work = sys.argv[1]
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
for arg in sys.argv[2:]:
    p = arg.split(","); x, y = float(p[0]), float(p[1]); d = p[2]; h = int(p[3]); lab = p[4] if len(p) > 4 else ""
    xi, yi = int(round(x)), int(round(y)); R = 14
    crop = np.ascontiguousarray(nm[yi - R - h:yi + R + h + 1, xi - R - h:xi + R + h + 1])
    L = cv2.cvtColor(crop, cv2.COLOR_BGR2LAB).astype(float)
    c = R + h
    if d == "h": rows = lambda o: L[c + o, c - h:c + h + 1]
    else: rows = lambda o: L[c - h:c + h + 1, c + o]
    prof = np.array([np.median(rows(o), axis=0) for o in range(-12, 13)])
    k = int(np.argmin(prof[12 - 3:12 + 4, 0])) - 3
    band = np.median(np.vstack([rows(k + o) for o in (-1, 0, 1)]), axis=0)
    ref = np.median(np.vstack([rows(k + s * o) for s in (-1, 1) for o in range(6, 11)]), axis=0)
    dd = band - ref
    print(f"{lab:>14} ({x},{y}) {d} h{h}: band L{band[0]:.0f} a{band[1]:.0f} b{band[2]:.0f} | ref L{ref[0]:.0f} a{ref[1]:.0f} b{ref[2]:.0f} | dL {dd[0]:+.0f} da {dd[1]:+.0f} db {dd[2]:+.0f}")
