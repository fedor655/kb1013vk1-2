"""hlines.py <work> x0 x1 y0 y1 [minfrac=0.6]: horizontal metal lines of a region (rows of high metal coverage,
grouped into lines) and the net-id runs along each line's centre row"""
import sys, os, collections
import numpy as np
w = sys.argv[1]; x0, x1, y0, y1 = map(int, sys.argv[2:6])
opt = dict(a.split("=", 1) for a in sys.argv[6:] if "=" in a)
mf = float(opt.get("minfrac", 0.6))
gM = np.asarray(np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r")[y0:y1, x0:x1])
cov = (gM >= 0).mean(axis=1)
rows = [i for i in range(len(cov)) if cov[i] >= mf]
lines = []
for i in rows:
    if lines and i - lines[-1][-1] <= 1: lines[-1].append(i)
    else: lines.append([i])
print(f"{len(lines)} horizontal lines with coverage >= {mf}")
for L in lines:
    yc = L[len(L) // 2]
    row = gM[yc]
    runs = []; cur = None; s = 0
    for i, v in enumerate(row.tolist()):
        if v != cur:
            if cur is not None: runs.append((s, i - 1, cur))
            cur = v; s = i
    runs.append((s, len(row) - 1, cur))
    big = [r for r in runs if r[2] >= 0 and r[1] - r[0] >= 30]
    nets = collections.Counter()
    for a, b, v in runs:
        if v >= 0: nets[v] += b - a + 1
    print(f"y {y0 + yc} (w {len(L)}): {len(nets)} nets; main " +
          ", ".join(f"{n}:{c}" for n, c in nets.most_common(4)) + "  | gaps " + str(sum(1 for r in runs if r[2] < 0 and r[1] - r[0] >= 2)))
