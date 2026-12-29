"""pcview.py <work> <tile> gx0 gy0 gx1 gy1 scale out : nm | m | pixel classes of extract.py (0 dark black,
1 field pink, 2 n+ olive, 3 bright core white, 4 p+ cyan, 5 other grey) for a global box inside one tile."""
import sys, os, json
import numpy as np, cv2
from scipy import ndimage as ndi
work, tid = sys.argv[1], sys.argv[2]
gx0, gy0, gx1, gy1 = map(int, sys.argv[3:7]); sc = int(sys.argv[7]); out = sys.argv[8]
td = os.path.join(work, "tiles", tid)
P = json.load(open(os.path.join(td, "netlist.json")))["params"]
t = [t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"] if t["id"] == tid][0]
ox, oy = t["ox"], t["oy"]
nm = cv2.imread(os.path.join(td, "nm.png")); mt = cv2.imread(os.path.join(td, "m.png"))
lab = cv2.cvtColor(cv2.GaussianBlur(nm, (3, 3), 0.8), cv2.COLOR_BGR2LAB).astype(np.float32)
L, A, B = lab[..., 0], lab[..., 1], lab[..., 2]
dark = L < P["dark_L"]
pc = np.full(L.shape, 5, np.uint8)
pc[(B <= P["p_b_max"]) & (A <= P["p_a_max"])] = 4
pc[(B >= P["n_b"]) & (A <= 126)] = 2
pc[(L >= P["core_L"]) & (A <= P["core_a_max"]) & (B < P["n_b"] + 8)] = 3
pc[A >= P["field_a"]] = 1
pc[dark] = 0
_bl, _nb = ndi.label(~dark)
_bA = np.zeros(_nb + 1); _bA[1:] = ndi.mean(A, _bl, np.arange(1, _nb + 1))
_dt = cv2.distanceTransform((~dark).astype(np.uint8), cv2.DIST_L2, 3)
_bw = np.zeros(_nb + 1); _bw[1:] = ndi.maximum(_dt, _bl, np.arange(1, _nb + 1))
_fz = (_bA[_bl] >= P["field_comp_a"]) & (_bw[_bl] >= P["field_min_halfw"]) & (A >= P["field_pix_a"]) & ~dark
pc[_fz] = 1
x0, x1, y0, y1 = gx0 - ox, gx1 - ox, gy0 - oy, gy1 - oy
col = np.array([[0, 0, 0], [180, 140, 230], [60, 160, 150], [255, 255, 255], [230, 200, 60], [128, 128, 128]], np.uint8)
a = nm[y0:y1, x0:x1]; b = mt[y0:y1, x0:x1]; c = col[pc[y0:y1, x0:x1]]
img = np.concatenate([a, np.full((a.shape[0], 2, 3), 255, np.uint8), b, np.full((a.shape[0], 2, 3), 255, np.uint8), c], 1)
img = cv2.resize(img, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
for k in range(0, y1 - y0, 10):
    cv2.putText(img, str(gy0 + k), (1, k * sc + 8), cv2.FONT_HERSHEY_SIMPLEX, 0.3, (0, 0, 255), 1)
cv2.imwrite(out, img)
print("params dark_L", P["dark_L"], "core_L", P["core_L"], "core_a_max", P["core_a_max"], "n_b", P["n_b"], "field_a", P["field_a"])
if len(sys.argv) > 9:
    px, py = int(sys.argv[9]) - ox, int(sys.argv[10]) - oy
    for yy in range(py - 6, py + 7, 2):
        print(gy0 + 0 if False else yy + oy, " ".join(f"{int(L[yy,xx]):3d}/{int(A[yy,xx]):3d}/{int(B[yy,xx]):3d}" for xx in range(px - 6, px + 7, 2)))
