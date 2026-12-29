"""winclf.py <work> <netlist> <cands.json> [out=...] [R=12] [nref=400]: gate-window score of candidate points.
Templates: the mean normalised no-metal crop (2R+1 square) around extracted transistors (not template / manual ones),
per type and orientation.  Score of a candidate = max NCC over the two types for its orientation; also the NCC
of the same crop shifted by +-3 px (best kept)."""
import sys, os, json, random
import numpy as np, cv2
work, nlp, cj = sys.argv[1:4]
opt = dict(x.split("=", 1) for x in sys.argv[4:] if "=" in x)
R = int(opt.get("R", 12)); nref = int(opt.get("nref", 400))
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
cache = {}
def tile_img(t):
    if t["id"] not in cache:
        if len(cache) > 12: cache.pop(next(iter(cache)))
        cache[t["id"]] = cv2.imread(os.path.join(work, "tiles", t["id"], "nm.png")).astype(np.float32).mean(-1)
    return cache[t["id"]]
def crop(x, y, r):
    x, y = int(round(x)), int(round(y))
    cand = [t for t in tiles if t["core"][0] <= x < t["core"][2] and t["core"][1] <= y < t["core"][3]]
    cand += [t for t in tiles if t not in cand and t["core"][0] - 150 <= x < t["core"][2] + 150 and t["core"][1] - 150 <= y < t["core"][3] + 150]
    for t in cand:
        im = tile_img(t)
        ya, xa = y - r - t["oy"], x - r - t["ox"]
        if ya >= 0 and xa >= 0 and ya + 2 * r + 1 <= im.shape[0] and xa + 2 * r + 1 <= im.shape[1]:
            return im[ya:ya + 2 * r + 1, xa:xa + 2 * r + 1]
    return None
def norm(a):
    a = a - a.mean(); s = a.std()
    return a / s if s > 1e-6 else a
nl = json.load(open(nlp)); T = nl["transistors"]
random.seed(1)
tpl = {}
for ty in ("p", "n"):
    for o in ("h", "v"):
        pool = [t for t in T if t["type"] == ty and t.get("orient") == o and str(t.get("tile", "")).startswith("t") and ":" not in str(t.get("tile", ""))]
        pool.sort(key=lambda t: (t["x"] // 300, t["y"] // 300))
        random.shuffle(pool)
        acc = []; 
        for t in pool:
            c = crop(t["x"], t["y"], R)
            if c is not None and c.shape == (2 * R + 1, 2 * R + 1): acc.append(norm(c))
            if len(acc) >= nref: break
        tpl[(ty, o)] = norm(np.mean(acc, 0)); print(ty, o, len(pool), "pool,", len(acc), "used")
C = json.load(open(cj))
for q in C:
    best = -1
    for dx in (-3, 0, 3):
        for dy in (-3, 0, 3):
            c = crop(q["x"] + dx, q["y"] + dy, R)
            if c is None or c.shape != (2 * R + 1, 2 * R + 1): continue
            c = norm(c)
            for ty in ("p", "n"):
                o = q.get("orient", "h")
                best = max(best, float((c * tpl[(ty, o)]).mean()))
    q["win"] = round(best, 3)
json.dump(C, open(opt.get("out", cj), "w"))
cv2.imwrite(opt.get("tplout", "wintpl.png"), np.hstack([cv2.resize(((tpl[k] - tpl[k].min()) / (np.ptp(tpl[k]) + 1e-6) * 255).astype(np.uint8), None, fx=4, fy=4, interpolation=cv2.INTER_NEAREST) for k in sorted(tpl)]))
print("scored", len(C))
