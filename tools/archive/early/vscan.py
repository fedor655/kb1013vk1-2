"""vscan.py <work> x0 x1 y [y ...]: metal net runs along horizontal scan lines (majority over 5 rows)"""
import sys, os, collections
import numpy as np
w = sys.argv[1]; x0, x1 = int(sys.argv[2]), int(sys.argv[3])
gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r")
for y in map(int, sys.argv[4:]):
    row = np.asarray(gM[y - 2:y + 3, x0:x1])
    runs = []; cur = None; s = x0
    for i in range(row.shape[1]):
        col = row[:, i]; col = col[col >= 0]
        v = collections.Counter(col.tolist()).most_common(1)[0][0] if len(col) else -1
        if v != cur:
            if cur is not None: runs.append((s, x0 + i - 1, cur))
            cur = v; s = x0 + i
    runs.append((s, x1 - 1, cur))
    runs = [r for r in runs if r[1] - r[0] >= 2 and r[2] != -1]
    print(f"y {y}:", " ".join(f"{a}-{b}:{v}" for a, b, v in runs))
