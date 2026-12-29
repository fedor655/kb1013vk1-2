"""Read the ROM array (NAND chains of p-transistors) from the no-metal photo.

Usage: python -I rom_extract.py <work> [out_dir]
Array: vertical grey diffusion chains between bright (thin-oxide) stripes, crossed by
64 horizontal metal word lines. At a crossing the chain is either interrupted by a
gate window (transistor present) or continuous (no transistor).

Steps: estimate the array tilt from the bright stripes, de-rotate the region, find
chain centres (midpoints of neighbouring bright stripes) and word-line rows (darkness
of the gaps along the chains, smoothed), then classify every crossing by the darkest
point of the chain near the row.
Writes rom_grid.json (chain x / row y in global coordinates per crossing),
rom_bits.npy (rows x chains, 1 = transistor present), rom_check.png (overlay sample).
"""
import sys, os, json
import numpy as np
import cv2
from scipy.signal import find_peaks
from scipy.ndimage import gaussian_filter1d

work = sys.argv[1]
out = sys.argv[2] if len(sys.argv) > 2 else work
X0, Y0, X1, Y1 = 2450, 4900, 6800, 6560
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
img = np.ascontiguousarray(nm[Y0:Y1, X0:X1])


def lab_of(im):
    lab = cv2.cvtColor(cv2.GaussianBlur(im, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.float32)
    return lab[..., 0], lab[..., 1]


def bright_cols(L, A, y0, y1):
    prof = ((A[y0:y1] < 121) & (L[y0:y1] > 160)).mean(0)
    pk, _ = find_peaks(prof, distance=12, height=0.5)
    return pk


L, A = lab_of(img)
top, bot = bright_cols(L, A, 250, 350), bright_cols(L, A, 1400, 1500)
sh = []
for t in top:
    j = np.argmin(abs(bot - (t - 4)))
    if abs(bot[j] - (t - 4)) <= 4: sh.append(bot[j] - t)
slope = np.median(sh) / 1150.0                     # dx per dy
theta = np.degrees(np.arctan(slope))
print(f"tilt: dx/dy = {slope:.5f} ({theta:.3f} deg)")
# de-rotate so that the chains become vertical
cx, cy = img.shape[1] / 2, img.shape[0] / 2
M = cv2.getRotationMatrix2D((cx, cy), -theta, 1.0)
rot = cv2.warpAffine(img, M, (img.shape[1], img.shape[0]), flags=cv2.INTER_CUBIC, borderMode=cv2.BORDER_REPLICATE)
Minv = cv2.invertAffineTransform(M)
L, A = lab_of(rot)
bs = bright_cols(L, A, 300, 1500)
chains = np.array([(bs[k] + bs[k + 1]) / 2 for k in range(len(bs) - 1) if 14 <= bs[k + 1] - bs[k] <= 21])
print("bright stripes", len(bs), "chains", len(chains))
xi = np.round(chains).astype(int)
prof = np.mean([L[:, xi + o] for o in (-1, 0, 1)], axis=0).T          # chains x y
gap = gaussian_filter1d((prof < 105).mean(0), 4)
pk, _ = find_peaks(gap, distance=16, prominence=0.02)
rows = pk[(pk + Y0 > 5010) & (pk + Y0 < 6470)]
print("rows", len(rows), "pitch", np.round(np.diff(rows).mean(), 2), "min/max spacing", np.diff(rows).min(), np.diff(rows).max())
mins = np.stack([prof[:, r - 6:r + 7].min(1) for r in rows])          # rows x chains
hist, edges = np.histogram(mins, bins=np.arange(20, 200, 10))
print("crossing minima histogram:", dict(zip(edges[:-1].astype(int).tolist(), hist.tolist())))
thr = 100.0
bits = (mins < thr).astype(np.uint8)
amb = ((mins > thr - 20) & (mins < thr + 20)).sum()
print(f"transistors {bits.sum()} of {bits.size} ({bits.mean():.3f}); ambiguous (within +-20 of {thr}): {amb}")


def to_global(x, y):
    p = Minv @ np.array([x, y, 1.0])
    return float(p[0] + X0), float(p[1] + Y0)


grid = dict(theta_deg=theta, rows=len(rows), chains=len(chains), threshold=thr,
            chain_x_rot=[float(c) for c in chains], row_y_rot=[int(r) for r in rows],
            region=[X0, Y0, X1, Y1], rot_matrix=M.tolist(),
            crossings=[[to_global(c, r) for c in chains] for r in rows])
os.makedirs(out, exist_ok=True)
json.dump(grid, open(os.path.join(out, "rom_grid.json"), "w"))
np.save(os.path.join(out, "rom_bits.npy"), bits)
np.save(os.path.join(out, "rom_mins.npy"), mins)
# check image: a sample of the de-rotated array with the decisions
sx0, sx1, sy0, sy1 = 1500, 1800, 600, 850
chk = cv2.resize(rot[sy0:sy1, sx0:sx1], None, fx=3, fy=3, interpolation=cv2.INTER_CUBIC)
for r_i, r in enumerate(rows):
    if not sy0 <= r < sy1: continue
    for c_i, c in enumerate(chains):
        if not sx0 <= c < sx1: continue
        p = (int((c - sx0) * 3), int((r - sy0) * 3))
        col = (0, 255, 0) if bits[r_i, c_i] else (0, 0, 255)
        if abs(mins[r_i, c_i] - thr) < 20: col = (0, 255, 255)
        cv2.circle(chk, p, 5, col, 2)
cv2.imwrite(os.path.join(out, "rom_check.png"), chk)
