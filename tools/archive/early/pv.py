"""pv.py <work> x0 y0 x1 y1 K out.png [net:color ...] [grid=G] [tr=1] [lab=1]
Side-by-side view of a die region: left = no-metal photo, right = metal photo (both composed from the tile cores).
Nets given as net:color are painted on the right (metal pixels from gnetM full colour, diffusion pixels from gnetD
half colour) and also outlined on the left.  Transistors of the current chip_netlist.json are marked on the left:
p = cyan x, n = orange x; with lab=1 the gate net id is written next to the mark.
colors: r g b y m c o w k(pink) l(lime) v(violet) t(teal)."""
import sys, os, json
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); K = float(sys.argv[6]); out = sys.argv[7]
rest = sys.argv[8:]
opt = dict(a.split("=", 1) for a in rest if "=" in a)
C = dict(r=(0, 0, 255), g=(0, 220, 0), b=(255, 100, 0), y=(0, 230, 255), m=(255, 0, 255), c=(255, 255, 0),
         o=(0, 140, 255), w=(255, 255, 255), k=(180, 105, 255), l=(0, 255, 170), v=(255, 0, 140), t=(160, 160, 0))
nets = [(int(a.split(":")[0]), C[a.split(":")[1]]) for a in rest if ":" in a and "=" not in a]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
def compose(L):
    img = np.zeros((y1 - y0, x1 - x0, 3), np.uint8)
    for t in tiles:
        cx0, cy0, cx1, cy1 = t["core"]
        ax0, ay0, ax1, ay1 = max(x0, cx0), max(y0, cy0), min(x1, cx1), min(y1, cy1)
        if ax0 >= ax1 or ay0 >= ay1: continue
        im = cv2.imread(os.path.join(work, "tiles", t["id"], L + ".png"))
        img[ay0 - y0:ay1 - y0, ax0 - x0:ax1 - x0] = im[ay0 - t["oy"]:ay1 - t["oy"], ax0 - t["ox"]:ax1 - t["ox"]]
    return img
nm, m = compose("nm"), compose("m")
if nets:
    gM = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
    sM = np.asarray(gM[y0:y1, x0:x1]); sD = np.asarray(gD[y0:y1, x0:x1])
    for n, col in nets:
        mk = sM == n; dk = sD == n
        m[dk] = (0.5 * m[dk] + 0.5 * np.array(col) * 0.6).astype(np.uint8)
        m[mk] = (0.35 * m[mk] + 0.65 * np.array(col)).astype(np.uint8)
        for k_, a in ((mk, 1.0), (dk, 0.6)):
            cnt, _ = cv2.findContours(k_.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
            cv2.drawContours(nm, cnt, -1, tuple(int(v * a) for v in col), 1)
up = lambda a: cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
Lm, Rm = up(nm), up(m)
if opt.get("tr", "1") == "1":
    nl = json.load(open(os.environ.get("NETLIST") or os.path.join(work, "chip_netlist.json")))
    for t in nl["transistors"]:
        if not (x0 <= t["x"] < x1 and y0 <= t["y"] < y1): continue
        X, Y = int((t["x"] - x0) * K), int((t["y"] - y0) * K)
        col = (255, 255, 0) if t["type"] == "p" else (0, 140, 255)
        cv2.drawMarker(Lm, (X, Y), col, cv2.MARKER_TILTED_CROSS, 9, 1)
        if opt.get("lab", "0") == "1":
            cv2.putText(Lm, str(t["g"]), (X + 4, Y - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (255, 255, 255), 2)
            cv2.putText(Lm, str(t["g"]), (X + 4, Y - 3), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 0, 0), 1)
G = int(opt.get("grid", "0"))
for img in (Lm, Rm):
    if not G: continue
    for gx in range((x0 // G + 1) * G, x1, G):
        X = int((gx - x0) * K); cv2.line(img, (X, 0), (X, 6), (0, 0, 255), 1)
        cv2.putText(img, str(gx), (X + 2, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 0, 255), 1)
    for gy in range((y0 // G + 1) * G, y1, G):
        Y = int((gy - y0) * K); cv2.line(img, (0, Y), (6, Y), (0, 0, 255), 1)
        cv2.putText(img, str(gy), (8, Y + 4), cv2.FONT_HERSHEY_SIMPLEX, 0.33, (0, 0, 255), 1)
if opt.get("only") == "nm": img = Lm
elif opt.get("only") == "m": img = Rm
else: img = np.hstack([Lm, np.full((Lm.shape[0], 4, 3), 255, np.uint8), Rm]) if opt.get("side", "1") == "1" else np.vstack([Lm, Rm])
cv2.imwrite(out, img); print(out, img.shape)
