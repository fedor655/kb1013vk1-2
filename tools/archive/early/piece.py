"""piece.py <work> L x y [gap] : the extracted piece (original tile label) under a point: bbox, size,
and other pieces of the same layer within `gap` px of it (possible breaks), per tile owning the point"""
import sys, os, json
import numpy as np
from scipy import ndimage as ndi
work, L = sys.argv[1], sys.argv[2]; x, y = float(sys.argv[3]), float(sys.argv[4]); gap = int(sys.argv[5]) if len(sys.argv) > 5 else 4
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
t = next(t for t in tiles if t["core"][0] <= x < t["core"][2] and t["core"][1] <= y < t["core"][3])
z = np.load(os.path.join(work, "tiles", t["id"], "labels.npz")); a = z["mreg"] if L == "M" else z["reg"]
lx, ly = int(round(x - t["ox"])), int(round(y - t["oy"]))
w = a[max(0, ly - 2):ly + 3, max(0, lx - 2):lx + 3].ravel(); w = w[w > 0]
if not len(w): sys.exit(f"{t['id']}: nothing at ({x},{y})")
lab = int(np.bincount(w).argmax()); m = a == lab
ys, xs = np.nonzero(m); ox, oy = t["ox"], t["oy"]
print(f"{t['id']} {L} label {lab}: bbox x {xs.min() + ox}..{xs.max() + ox} y {ys.min() + oy}..{ys.max() + oy}, {len(ys)} px")
d = ndi.binary_dilation(m, iterations=gap)
near = sorted(set(a[d & ~m].tolist()) - {0, lab})
for n in near:
    mm = a == n; yy, xx = np.nonzero(mm)
    # closest approach
    dd = ndi.distance_transform_edt(~m)
    k = np.argmin(np.where(mm, dd, 1e9)); ky, kx = np.unravel_index(k, a.shape)
    print(f"   near label {n}: bbox x {xx.min() + ox}..{xx.max() + ox} y {yy.min() + oy}..{yy.max() + oy}, {len(yy)} px; "
          f"closest at ({kx + ox},{ky + oy}) dist {dd[ky, kx]:.1f}")
