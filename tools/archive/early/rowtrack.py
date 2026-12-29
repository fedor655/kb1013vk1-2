"""rowtrack.py <work> y [y ...] [x0=2300] [x1=7300] [xs=3900] [json=out.json] : follow decoder rows (metal, gnetM)
from x = xs both ways.  At each x the run of one net in the column nearest to the tracked y (|dy| <= 5) is taken;
the tracked y follows the run centre (smoothed) when the run is 6..16 px tall.  Prints the net runs along each row
(gaps = no metal run, e.g. at a gate-window ring) and the row's y at a few x."""
import sys, os, json, collections
import numpy as np
w = sys.argv[1]
opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
ys = [int(a) for a in sys.argv[2:] if "=" not in a]
x0, x1, xs = int(opt.get("x0", 2300)), int(opt.get("x1", 7300)), int(opt.get("xs", 3900))
gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r")
A = np.asarray(gM[min(ys) - 40:max(ys) + 60, x0:x1 + 1]); Y0 = min(ys) - 40


def runs_of(col):
    out = []; s = 0
    for i in range(1, len(col) + 1):
        if i == len(col) or col[i] != col[s]:
            if col[s] >= 0: out.append((s, i - 1, int(col[s])))
            s = i
    return out


def track(y, xr):
    yy = float(y); res = {}; ypos = {}
    for x in xr:
        c = A[:, x - x0]
        best = None
        for a, b, n in runs_of(c):
            yc = (a + b) / 2 + Y0
            if a + Y0 - 1 <= yy <= b + Y0 + 1 or abs(yc - yy) <= 5:
                d = abs(yc - yy)
                if best is None or d < best[0]: best = (d, a, b, n, yc)
        if best is None: res[x] = -1; continue
        d, a, b, n, yc = best
        res[x] = n
        if 6 <= b - a + 1 <= 16: yy = 0.85 * yy + 0.15 * yc
        ypos[x] = yy
    return res, ypos


allr = {}
for y in ys:
    r1, p1 = track(y, range(xs, x1 + 1)); r2, p2 = track(y, range(xs, x0 - 1, -1))
    r = {**r2, **r1}; p = {**p2, **p1}
    seq = [(x, r[x]) for x in range(x0, x1 + 1)]
    runs = []
    for x, n in seq:
        if runs and runs[-1][2] == n: runs[-1][1] = x
        else: runs.append([x, x, n])
    # merge tiny gaps
    txt = "  ".join(f"{a}-{b}:{n}" for a, b, n in runs if not (n == -1 and b - a < 2))
    yat = " ".join(f"{x}:{p[x]:.0f}" for x in range(2500, x1 + 1, 700) if x in p)
    print(f"row y{y}: {txt}\n      y at x: {yat}")
    allr[y] = dict(runs=runs, y={x: p[x] for x in range(x0, x1 + 1, 50) if x in p})
if "json" in opt: json.dump(allr, open(opt["json"], "w"))
