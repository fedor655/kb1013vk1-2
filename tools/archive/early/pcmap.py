"""pcmap.py <work> tile x0 y0 x1 y1 [step] : extract.py pixel classes (global coords) as chars
 # dark, . field, n n+, o core, p p+, ? other ; plus L/A/B means for the box"""
import sys, os, json
import numpy as np, cv2
work, tid = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); st = int(sys.argv[7]) if len(sys.argv) > 7 else 1
t = next(t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"] if t["id"] == tid)
nm = cv2.imread(os.path.join(work, "tiles", tid, "nm.png"))
P = dict(dark_L=100, field_a=136, n_b=124, p_b_max=118, core_L=143, core_a_max=127.5, p_a_max=128)
lab = cv2.cvtColor(cv2.GaussianBlur(nm, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.float32)
L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
pc = np.full(L.shape, 5, np.uint8)
pc[(B <= P["p_b_max"]) & (A <= P["p_a_max"])] = 4
pc[(B >= P["n_b"]) & (A <= 126)] = 2
pc[(L >= P["core_L"]) & (A <= P["core_a_max"]) & (B < P["n_b"] + 8)] = 3
pc[A >= P["field_a"]] = 1
pc[L < P["dark_L"]] = 0
ch = "#.nop?"
ox, oy = t["ox"], t["oy"]
sub = pc[y0 - oy:y1 - oy:st, x0 - ox:x1 - ox:st]
print("      " + "".join(str((x0 + i * st) // 10 % 10) if (x0 + i * st) % 10 < st else " " for i in range(sub.shape[1])))
for r, row in enumerate(sub): print(f"{y0 + st * r:5d} " + "".join(ch[v] for v in row))
def stat(x, y):
    return tuple(round(float(v[y - oy, x - ox]), 1) for v in (L, A, B))
if len(sys.argv) > 8:
    for p in sys.argv[8:]:
        x, y = map(int, p.split(",")); print(p, "LAB", stat(x, y))
