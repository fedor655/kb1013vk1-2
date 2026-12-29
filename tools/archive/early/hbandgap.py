"""hbandgap.py <work> <netlist> y0 y1 [x0=0] [x1=W] [maxgap=20] [minw=4]: vertical metal wires cut by a horizontal band.
For every column x in [x0, x1]: the last metal pixel at or above the band top (searching up from y0 within 6 px) and
the first one at or below the band bottom (down from y1 within 6 px); if the rows between are all non-metal (gap <=
maxgap) and the nets differ, the column is a crossing.  Runs of columns with the same (above, below) pair and width >=
minw are listed with both nets' gate / S/D counts and names; '=' marks pairs already in one net."""
import sys, os, json, collections
import numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[4:] if "=" in x)
work = a[0]; nl = json.load(open(a[1])); y0, y1 = int(a[2]), int(a[3])
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r")
H, W = M.shape
x0, x1 = int(opt.get("x0", 0)), int(opt.get("x1", W))
maxgap, minw = int(opt.get("maxgap", 20)), int(opt.get("minw", 4))
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
g, sd = collections.Counter(), collections.Counter()
for t in nl["transistors"]:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1
sub = np.asarray(M[y0 - 6:y1 + 7, x0:x1])
runs = []; cur = None
for j in range(sub.shape[1]):
    col = sub[:, j]
    up = [i for i in range(0, 7) if col[i] >= 0]
    dn = [i for i in range(len(col) - 7, len(col)) if col[i] >= 0]
    pair = None
    if up and dn:
        iu, idn = max(up), min(dn)
        if idn - iu - 1 <= maxgap and (col[iu + 1:idn] < 0).all():
            pair = (int(col[iu]), int(col[idn]), iu + y0 - 6, idn + y0 - 6)
    key = pair[:2] if pair else None
    if cur and key == cur[0] and j == cur[2] + 1:
        cur[2] = j; cur[3].append(pair)
    else:
        if cur: runs.append(cur)
        cur = [key, j, j, [pair]] if key else None
if cur: runs.append(cur)
def lab(n): return f"{n}{'(' + names[n] + ')' if n in names else ''}[g{g[n]} sd{sd[n]}]"
k = 0
for key, j0, j1, ps in runs:
    if j1 - j0 + 1 < minw: continue
    a_, b_ = key
    ya = max(p[2] for p in ps); yb = min(p[3] for p in ps)
    k += 1
    print(f"x {x0 + j0}-{x0 + j1} (w {j1 - j0 + 1}) gap y {ya + 1}-{yb - 1}: {lab(a_)} {'=' if a_ == b_ else '|'} {lab(b_)}")
print(k, "runs")
