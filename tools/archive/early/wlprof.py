"""wlprof.py <work> <grid.json> : metal brightness profile across the ROM rows at several x, band centres vs the grid"""
import sys, os, json
import numpy as np, cv2
work, gp = sys.argv[1], sys.argv[2]
gr = json.load(open(gp)); M = np.array(gr["rot_matrix"]); RY = np.array(gr["row_y_rot"], float); CX = np.array(gr["chain_x_rot"], float)
x0r, y0r = gr["region"][0], gr["region"][1]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
def crop(L, x0, y0, x1, y1):
    img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for t in tiles:
        cx0, cy0, cx1, cy1 = t["core"]
        ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
        if ax0 >= ax1 or ay0 >= ay1: continue
        im = cv2.imread(os.path.join(work, "tiles", t["id"], L + ".png"))
        img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    return img
Minv = np.linalg.inv(np.vstack([M, [0, 0, 1]]))
def g2r(x, y): return M @ np.array([x - x0r, y - y0r, 1.0])
def r2g(xr, yr): v = Minv @ np.array([xr, yr, 1.0]); return v[0] + x0r, v[1] + y0r
for xr in (CX[0] + 8.75, CX[60] + 8.75, CX[120] + 8.75, CX[200] + 8.75, CX[-1] - 8.75, CX[-1] + 17, CX[-1] + 32):
    gx, gy = r2g(xr, RY[0] - 30)
    gx2, gy2 = r2g(xr, RY[-1] + 30)
    X0, Y0, X1, Y1 = int(gx) - 3, int(gy), int(gx) + 4, int(gy2) + 1
    im = crop("m", X0, Y0, X1, Y1)
    L = cv2.cvtColor(im, cv2.COLOR_BGR2LAB)[..., 0].astype(float).mean(1)
    # band centres: runs above 170 (smoothed)
    Ls = np.convolve(L, np.ones(3) / 3, "same")
    on = Ls >= 165
    runs, s = [], None
    for i, v in enumerate(on):
        if v and s is None: s = i
        if not v and s is not None: runs.append((s, i - 1)); s = None
    cents = [(a + b) / 2 + Y0 for a, b in runs if b - a >= 4]
    cr = [g2r(gx, c)[1] for c in cents]
    # match to rows
    d = [min(abs(c - RY)) for c in cr]
    near = [RY[np.argmin(abs(c - RY))] for c in cr]
    offs = [round(c - n, 1) for c, n in zip(cr, near)]
    print(f"x_rot {xr:7.1f} (x {gx:.0f}): {len(cents)} bands; first {['%.1f' % c for c in cr[:4]]} last {['%.1f' % c for c in cr[-3:]]}")
    print("   offsets vs grid:", offs[:6], "...", offs[-4:], " median", np.median(offs) if offs else None)
