"""netview.py <work> NETS x0 y0 x1 y1 K out.png [m|nm] : photo crop with the given nets (comma list) highlighted:
metal red/orange/yellow per net, diffusion magenta/cyan; other metal outlined grey; transistors with a
terminal on a highlighted net: G = cross, S/D = filled dot (n blue, p red); labels give the net index."""
import sys, os, json, pickle
from collections import defaultdict
import numpy as np, cv2
work = sys.argv[1]; nets = [int(v) for v in sys.argv[2].split(",")]
x0, y0, x1, y1, K = map(int, sys.argv[3:8]); out = sys.argv[8]; base = sys.argv[9] if len(sys.argv) > 9 else "m"
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
pn = defaultdict(dict)
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[1] in ("M", "D") and isinstance(k[0], str):
        n = gid.get(int(comp[i]))
        if n is not None: pn[k[0]][(k[1], int(k[2]))] = n
W, H = x1 - x0, y1 - y0
img = np.zeros((H, W, 3), np.uint8); lm = np.full((H, W), -2, np.int64); ld = np.full((H, W), -2, np.int64)
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
    if ax0 >= ax1 or ay0 >= ay1: continue
    d = os.path.join(work, "tiles", t["id"])
    ph = cv2.imread(os.path.join(d, base + ".png")); z = np.load(os.path.join(d, "sub.npz"))
    sx, sy = slice(ax0 - t["ox"], ax1 - t["ox"]), slice(ay0 - t["oy"], ay1 - t["oy"])
    img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = ph[sy, sx]
    for L, arr, dst in (("M", z["smreg"], lm), ("D", z["sreg"], ld)):
        a = arr[sy, sx]; mx = int(a.max()) + 1
        lut = np.full(mx, -1, np.int64)
        for (L_, lab), n in pn[t["id"]].items():
            if L_ == L and lab < mx: lut[lab] = n
        r = lut[a]; r[a == 0] = -2
        dst[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = r
img = cv2.resize(img, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
lm = cv2.resize(lm.astype(np.float32), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST).astype(np.int64)
ld = cv2.resize(ld.astype(np.float32), None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST).astype(np.int64)
mcol = [(0, 0, 255), (0, 140, 255), (0, 230, 230), (255, 0, 255)]
dcol = [(255, 0, 255), (255, 255, 0), (255, 128, 0), (128, 255, 0)]
edge = cv2.morphologyEx((lm >= -1).astype(np.uint8), cv2.MORPH_GRADIENT, np.ones((3, 3), np.uint8)).astype(bool)
img[edge] = (150, 150, 150)
for j, n in enumerate(nets):
    m = lm == n; img[m] = (0.35 * img[m] + 0.65 * np.array(mcol[j % 4])).astype(np.uint8)
    m = ld == n; img[m] = (0.35 * img[m] + 0.65 * np.array(dcol[j % 4])).astype(np.uint8)
for t in nl["transistors"]:
    X, Y = (t["x"] - x0) * K, (t["y"] - y0) * K
    if not (0 <= X < W * K and 0 <= Y < H * K): continue
    col = (255, 80, 0) if t["type"] == "n" else (0, 0, 255)
    hit = False
    if t["g"] in nets:
        cv2.drawMarker(img, (int(X), int(Y)), (255, 255, 255), cv2.MARKER_CROSS, 3 * K + 4, 2); hit = True
    for k in ("s", "d"):
        if t[k] in nets:
            cv2.circle(img, (int(X), int(Y)), K + 3, col, -1); hit = True
    if not hit:
        cv2.rectangle(img, (int(X) - K, int(Y) - K), (int(X) + K, int(Y) + K), col, 1)
cv2.imwrite(out, img)
print(out, img.shape)
