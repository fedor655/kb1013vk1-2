# dangview.py work netlist x0 y0 x1 y1 zoom out -- transistors: S/D side dot red if dangling, green if connected
import sys, os, json, numpy as np, cv2
from collections import Counter
work, nlp = sys.argv[1], sys.argv[2]; x0, y0, x1, y1, K = map(int, sys.argv[3:8]); out = sys.argv[8]
nl = json.load(open(nlp)); T = nl["transistors"]
cnt = Counter(); g = Counter()
for t in T:
    for k in ("s", "d"): cnt[t[k]] += 1
    g[t["g"]] += 1
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); m = np.load(os.path.join(work, "full", "m.npy"), mmap_mode="r")
A = cv2.resize(np.ascontiguousarray(nm[y0:y1, x0:x1]), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
B = cv2.resize(np.ascontiguousarray(m[y0:y1, x0:x1]), None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
for t in T:
    if not (x0 <= t["x"] < x1 and y0 <= t["y"] < y1) or t["tile"] == "ROM": continue
    cx, cy = (t["x"] - x0) * K, (t["y"] - y0) * K
    dx, dy = (0, 5 * K) if t["orient"] == "v" else (5 * K, 0)
    for k, sg in (("s", -1), ("d", 1)):
        n = t[k]; ok = not (cnt[n] == 1 and g[n] == 0)
        p = (int(cx + sg * dx), int(cy + sg * dy))
        for im in (A, B): cv2.circle(im, p, 2 * K // 2 + 1, (0, 220, 0) if ok else (0, 0, 255), -1)
    for im in (A, B):
        cv2.putText(im, t["type"], (int(cx) + 3, int(cy) - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (255, 255, 0), 1)
cv2.imwrite(out, np.hstack([A, np.full((A.shape[0], 4, 3), 255, np.uint8), B]))
