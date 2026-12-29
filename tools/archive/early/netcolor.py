"""netcolor.py <work> x0 y0 x1 y1 K out.png [lab=1] [tr=1]: every metal net of the region in its own colour on the
metal photo (right), every diffusion net on the no-metal photo (left), net ids written at the piece centroids,
transistors marked (p cyan, n orange) with their gate id."""
import sys, os, json, colorsys
import numpy as np, cv2
work = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); K = float(sys.argv[6]); out = sys.argv[7]
opt = dict(a.split("=", 1) for a in sys.argv[8:] if "=" in a)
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
gM = np.asarray(np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r")[y0:y1, x0:x1])
gD = np.asarray(np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")[y0:y1, x0:x1])
def col(n):
    h = (n * 0.61803398875) % 1.0
    r, g, b = colorsys.hsv_to_rgb(h, 0.85, 1.0)
    return np.array([b * 255, g * 255, r * 255])
labels = []
for img, g in ((m, gM), (nm, gD)):
    for n in np.unique(g):
        if n < 0: continue
        mk = g == n
        img[mk] = (0.45 * img[mk] + 0.55 * col(int(n))).astype(np.uint8)
up = lambda a: cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_NEAREST)
Lm, Rm = up(nm), up(m)
def put(img, txt, X, Y, c=(255, 255, 255)):
    cv2.putText(img, txt, (X, Y), cv2.FONT_HERSHEY_SIMPLEX, 0.32, (0, 0, 0), 2)
    cv2.putText(img, txt, (X, Y), cv2.FONT_HERSHEY_SIMPLEX, 0.32, c, 1)
if opt.get("lab", "1") == "1":
    for img, g in ((Rm, gM), (Lm, gD)):
        for n in np.unique(g):
            if n < 0: continue
            cnt, lab_ = cv2.connectedComponents((g == n).astype(np.uint8))
            for i in range(1, cnt):
                ys, xs = np.nonzero(lab_ == i)
                if len(ys) < 12: continue
                j = len(ys) // 2
                put(img, str(int(n)), int(xs[j] * K) - 8, int(ys[j] * K) + 3)
if opt.get("tr", "1") == "1":
    nl = json.load(open(os.path.join(work, "chip_netlist.json")))
    for t in nl["transistors"]:
        if not (x0 <= t["x"] < x1 and y0 <= t["y"] < y1): continue
        X, Y = int((t["x"] - x0) * K), int((t["y"] - y0) * K)
        c = (255, 255, 0) if t["type"] == "p" else (0, 140, 255)
        cv2.drawMarker(Lm, (X, Y), c, cv2.MARKER_TILTED_CROSS, 11, 2)
        put(Lm, f"g{t['g']}", X + 5, Y - 4, c)
G = int(opt.get("grid", "0"))
if G:
    for img in (Lm, Rm):
        for gx in range((x0 // G + 1) * G, x1, G):
            X = int((gx - x0) * K); cv2.line(img, (X, 0), (X, 6), (0, 0, 255), 1); put(img, str(gx), X + 2, 12, (0, 0, 255))
        for gy in range((y0 // G + 1) * G, y1, G):
            Y = int((gy - y0) * K); cv2.line(img, (0, Y), (6, Y), (0, 0, 255), 1); put(img, str(gy), 8, Y + 4, (0, 0, 255))
cv2.imwrite(out, np.hstack([Lm, np.full((Lm.shape[0], 4, 3), 255, np.uint8), Rm])); print(out)
