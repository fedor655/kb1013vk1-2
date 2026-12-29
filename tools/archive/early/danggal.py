"""danggal.py <work> <kind> <N> <seed> <out> : gallery of dangling S/D terminals in the logic.
kind: p-sig | n-sig | p-dang | n-dang | p-sdonly | n-sdonly (transistor type - what the other S/D is).
Each cell: no-metal | metal, 2x, the transistor marked (cross = gate centre), dangling-side net's pieces tinted."""
import sys, os, json, random
from collections import Counter
import numpy as np, cv2
work, kind, N, seed, outp = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4]), sys.argv[5]
nl = json.load(open(os.path.join(work, "chip_netlist.json"))); T = nl["transistors"]
sd = Counter(); g = Counter()
for t in T:
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]] += 1
    if t["g"] is not None: g[t["g"]] += 1
want_t, want_o = kind.split("-")
cases = []
for t in T:
    tl = str(t["tile"])
    if tl.startswith(("ROM", "RAM")) or t["type"] != want_t: continue
    for k, o in (("s", "d"), ("d", "s")):
        n = t[k]
        if n is None or sd[n] != 1 or g.get(n, 0) or n in (1, 17): continue
        on = t[o]
        other = "VDD" if on == 1 else "VSS" if on == 17 else ("sig" if g.get(on, 0) else ("dang" if sd.get(on, 0) == 1 else "sdonly"))
        if other == want_o: cases.append((t, n, on))
random.seed(seed); random.shuffle(cases)
print(len(cases), "cases")
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
gm = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
gD = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
R = 60; Z = 2
cells = []
for t, n, on in cases[:N]:
    x, y = int(round(t["x"])), int(round(t["y"]))
    a = np.ascontiguousarray(nm[y - R:y + R, x - R:x + R]).copy()
    b = np.ascontiguousarray(gm[y - R:y + R, x - R:x + R]).copy()
    d = np.asarray(gD[y - R:y + R, x - R:x + R])
    ov = a.copy(); ov[d == n] = (0, 0, 255); ov[d == on] = (0, 255, 0)
    a = cv2.addWeighted(a, 0.6, ov, 0.4, 0)
    im = np.hstack([cv2.resize(a, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC),
                    cv2.resize(b, None, fx=Z, fy=Z, interpolation=cv2.INTER_CUBIC)])
    for off in (0, 2 * R * Z):
        cv2.drawMarker(im, (R * Z + off, R * Z), (255, 255, 255), cv2.MARKER_CROSS, 14, 1)
    cv2.putText(im, f"{t['type']} ({x},{y}) dang {n} other {on}", (3, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (255, 255, 255), 1)
    cells.append(im)
cols = 2
rows = (len(cells) + cols - 1) // cols
h, w = cells[0].shape[:2]
G = np.zeros((rows * (h + 4), cols * (w + 4), 3), np.uint8)
for k, c in enumerate(cells):
    r_, q_ = divmod(k, cols)
    G[r_ * (h + 4):r_ * (h + 4) + h, q_ * (w + 4):q_ * (w + 4) + w] = c
cv2.imwrite(outp, G)
for t, n, on in cases[:N]:
    print(t["id"], t["type"], (t["x"], t["y"]), "dangling", n, "other", on, t["tile"])
