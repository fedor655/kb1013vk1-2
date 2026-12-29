"""Paint global nets over the die (debugging shorts / opens).

Usage: python -I shownet.py <work> <out.jpg> <scale> NET[,NET...] [--box x0 y0 x1 y1] [--bg m|nm]
Needs egraph.pkl / egraph_comp.npy / egraph_gid.json (egraph.py build). Diffusion of the
first net is painted yellow, its metal magenta; the second net green / orange, the third
white / red. Each tile paints only its own core. --box: global region (full resolution).
"""
import sys, os, json, pickle
import numpy as np
import cv2

work, out, K = sys.argv[1], sys.argv[2], int(sys.argv[3])
# NET[,NET...]: one colour each; NET+NET+...: a group painted in one colour
groups = [[int(n) for n in g.split("+")] for g in sys.argv[4].split(",")]
box = None
if "--box" in sys.argv:
    i = sys.argv.index("--box"); box = list(map(int, sys.argv[i + 1:i + 5]))
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
gi_of = {n: gi for gi, g in enumerate(groups) for n in g}
want = {c: gi_of[n] for c, n in gid.items() if n in gi_of}
by_tile = {}
for node, key in enumerate(D["key"]):
    if key[0] == "ROM": continue
    ni = want.get(int(comp[node]))
    if ni is not None:
        by_tile.setdefault(key[0], []).append((key[1], key[2], ni))
bgname = sys.argv[sys.argv.index("--bg") + 1] if "--bg" in sys.argv else "nm"
nm = np.load(os.path.join(work, "full", bgname + ".npy"), mmap_mode="r")
x0, y0, x1, y1 = box or [0, 0, nm.shape[1], nm.shape[0]]
# work at the output scale (the whole die at full resolution does not fit in memory)
img = (np.ascontiguousarray(nm[y0:y1:K, x0:x1:K]).astype(np.uint16) * 115 // 256).astype(np.uint8)
cols = [((0, 230, 255), (255, 0, 255)), ((0, 255, 0), (255, 128, 0)), ((255, 255, 255), (0, 0, 255))]
for tid, lst in by_tile.items():
    t = tiles[tid]; c = t["core"]
    cx0, cy0, cx1, cy1 = max(c[0], x0), max(c[1], y0), min(c[2], x1), min(c[3], y1)
    if cx0 >= cx1 or cy0 >= cy1: continue
    z = np.load(os.path.join(work, "tiles", tid, "sub.npz"))
    sl = (slice(cy0 - t["oy"], cy1 - t["oy"]), slice(cx0 - t["ox"], cx1 - t["ox"]))
    arrs = {"D": z["sreg"][sl], "M": z["smreg"][sl]}
    oy_, ox_ = (cy0 - y0) // K, (cx0 - x0) // K
    w_, h_ = -(-(cx1 - cx0) // K), -(-(cy1 - cy0) // K)
    for kind in ("M", "D"):
        for gi in sorted({ni for k_, _, ni in lst if k_ == kind}):
            labs = [lab_ for k_, lab_, ni in lst if k_ == kind and ni == gi]
            m = np.isin(arrs[kind], labs).astype(np.uint8) * 255
            if K > 1: m = cv2.resize(m, (w_, h_), interpolation=cv2.INTER_AREA)
            m = m > 0
            hh, ww = min(m.shape[0], img.shape[0] - oy_), min(m.shape[1], img.shape[1] - ox_)
            img[oy_:oy_ + hh, ox_:ox_ + ww][m[:hh, :ww]] = cols[gi % 3][0 if kind == "D" else 1]
cv2.imwrite(out, img, [cv2.IMWRITE_JPEG_QUALITY, 90])
print(img.shape)
