"""wellcol.py <work> <netlist> <adds.json>: field colour around a point (no-metal photo, ring 13..20 px, pixels that are
not diffusion in gnetD): mean (B, G, R) and G - (R + B)/2 ('greenness'); calibrated on extracted transistors of each type."""
import sys, os, json, random
import numpy as np, cv2
work, nlp, aj = sys.argv[1:4]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
D = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
cache = {}
def tile_img(t):
    if t["id"] not in cache:
        if len(cache) > 12: cache.pop(next(iter(cache)))
        cache[t["id"]] = cv2.imread(os.path.join(work, "tiles", t["id"], "nm.png")).astype(np.float32)
    return cache[t["id"]]
def crop(x, y, r):
    x, y = int(round(x)), int(round(y))
    for t in tiles:
        if not (t["core"][0] - 150 <= x < t["core"][2] + 150 and t["core"][1] - 150 <= y < t["core"][3] + 150): continue
        im = tile_img(t); ya, xa = y - r - t["oy"], x - r - t["ox"]
        if ya >= 0 and xa >= 0 and ya + 2 * r + 1 <= im.shape[0] and xa + 2 * r + 1 <= im.shape[1]:
            return im[ya:ya + 2 * r + 1, xa:xa + 2 * r + 1]
    return None
yy, xx = np.mgrid[-20:21, -20:21]; ring = (xx * xx + yy * yy >= 13 * 13) & (xx * xx + yy * yy <= 20 * 20)
def green(x, y):
    c = crop(x, y, 20)
    if c is None: return None
    d = np.asarray(D[int(y) - 20:int(y) + 21, int(x) - 20:int(x) + 21]) >= 0
    m = ring & ~d
    if m.sum() < 30: return None
    b, g, r = [float(c[:, :, k][m].mean()) for k in range(3)]
    return g - (r + b) / 2
nl = json.load(open(nlp)); T = [t for t in nl["transistors"] if str(t.get("tile", "")).startswith("t") and ":" not in str(t.get("tile", ""))]
random.seed(2); random.shuffle(T)
for ty in ("p", "n"):
    v = [green(t["x"], t["y"]) for t in [t for t in T if t["type"] == ty][:300]]
    v = np.array([q for q in v if q is not None])
    print(ty, "greenness: median %.1f, 10-90%% %.1f .. %.1f" % (np.median(v), np.percentile(v, 10), np.percentile(v, 90)))
A = json.load(open(aj))
for a in A:
    a["green"] = green(a["x"], a["y"])
json.dump(A, open(aj, "w"), indent=0)
for a in A:
    print(a["type"], a["x"], a["y"], None if a["green"] is None else round(a["green"], 1))
