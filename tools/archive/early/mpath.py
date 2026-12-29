"""mpath.py <work> L x1 y1 x2 y2 [tile] : shortest path INSIDE one sub-piece (layer L, the piece
under point 1) from point 1 to point 2, with the local width (distance transform) along it;
the narrowest spots are where a false bridge would be."""
import sys, os, json
from collections import deque
import numpy as np, cv2
args = [a for a in sys.argv if not a.startswith("--cut=")]
cuts = [tuple(map(float, a[6:].split(","))) for a in sys.argv if a.startswith("--cut=")]
work, L = args[1], args[2]; x1, y1, x2, y2 = map(int, args[3:7])
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
if len(args) > 7: t = next(t for t in tiles if t["id"] == args[7])
else: t = next(t for t in tiles if t["core"][0] <= x1 < t["core"][2] and t["core"][1] <= y1 < t["core"][3])
z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz")); a = z["smreg"] if L == "M" else z["sreg"]
ox, oy = t["ox"], t["oy"]
def lab(x, y):
    v = a[y - oy - 1:y - oy + 2, x - ox - 1:x - ox + 2].ravel(); v = v[v > 0]
    return int(np.bincount(v).argmax()) if len(v) else 0
l1, l2 = lab(x1, y1), lab(x2, y2)
print(t["id"], "labels", l1, l2)
if not l1 or l1 != l2: sys.exit("points are not on one piece in this tile")
m = (a == l1).astype(np.uint8)
for cx1, cy1, cx2, cy2 in cuts:      # same as egraph sub_cuts: a 2 px line removed
    cm = np.zeros(m.shape, np.uint8)
    cv2.line(cm, (int(round(cx1 - ox)), int(round(cy1 - oy))), (int(round(cx2 - ox)), int(round(cy2 - oy))), 1, 2)
    m[cm > 0] = 0
dt = cv2.distanceTransform(m, cv2.DIST_L2, 3)
H, W = m.shape
def near(x, y):
    ys, xs = np.nonzero(m); i = np.argmin((xs - x) ** 2 + (ys - y) ** 2); return int(xs[i]), int(ys[i])
s = near(x1 - ox, y1 - oy); g = near(x2 - ox, y2 - oy)
# widest-path flavoured BFS: plain BFS but report bottleneck
prev = -np.ones((H, W), np.int64); seen = np.zeros((H, W), bool)
q = deque([s]); seen[s[1], s[0]] = True
while q:
    x, y = q.popleft()
    if (x, y) == g: break
    for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
        u, v = x + dx, y + dy
        if 0 <= u < W and 0 <= v < H and m[v, u] and not seen[v, u]:
            seen[v, u] = True; prev[v, u] = y * W + x; q.append((u, v))
path = []; c = g
while c != s:
    path.append(c); p = prev[c[1], c[0]]
    if p < 0: sys.exit("no path: the cuts separate the two points")
    c = (int(p % W), int(p // W))
path.append(s); path.reverse()
ws = [float(dt[y, x]) for x, y in path]
print(f"path length {len(path)} px; min half-width {min(ws):.1f}")
step = max(1, len(path) // 40)
for i in range(0, len(path), step):
    x, y = path[i]; print(f"  ({x + ox},{y + oy}) w {ws[i]:.1f}")
# the narrowest local minima
order = sorted(range(len(path)), key=lambda i: ws[i])
shown = []
for i in order:
    if all(abs(i - j) > 6 for j in shown): shown.append(i)
    if len(shown) >= 6: break
print("narrowest:", [(path[i][0] + ox, path[i][1] + oy, round(ws[i], 1)) for i in shown])
