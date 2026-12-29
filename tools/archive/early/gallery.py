"""gallery.py <work> <cands.json> <filter-expr> N half scale out [seed] : crops (nm | m) around candidates,
in a grid, each labelled with its index. filter-expr is evaluated with r = the candidate dict."""
import sys, os, json, random
import numpy as np, cv2
work, cj, fx, N, hw, sc, out = sys.argv[1], sys.argv[2], sys.argv[3], int(sys.argv[4]), int(sys.argv[5]), int(sys.argv[6]), sys.argv[7]
seed = int(sys.argv[8]) if len(sys.argv) > 8 else 1
R = [r for r in json.load(open(cj)) if eval(fx)]
random.seed(seed); sel = random.sample(range(len(R)), min(N, len(R))) if len(R) > N else list(range(len(R)))
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
cache = {}
cells = []
for k in sel:
    r = R[k]
    if "tile" not in r:
        r["tile"] = next(tt["id"] for tt in tiles.values() if tt["core"][0] <= r["x"] < tt["core"][2] and tt["core"][1] <= r["y"] < tt["core"][3])
    t = tiles[r["tile"]]
    if r["tile"] not in cache:
        cache.clear(); td = os.path.join(work, "tiles", r["tile"])
        cache[r["tile"]] = (cv2.imread(os.path.join(td, "nm.png")), cv2.imread(os.path.join(td, "m.png")))
    nm, mt = cache[r["tile"]]
    x, y = int(round(r["x"] - t["ox"])), int(round(r["y"] - t["oy"]))
    def crop(im):
        p = np.zeros((2 * hw, 2 * hw, 3), np.uint8)
        y0, x0 = y - hw, x - hw
        ys0, xs0 = max(0, y0), max(0, x0); ys1, xs1 = min(im.shape[0], y0 + 2 * hw), min(im.shape[1], x0 + 2 * hw)
        p[ys0 - y0:ys1 - y0, xs0 - x0:xs1 - x0] = im[ys0:ys1, xs0:xs1]
        return p
    cell = np.concatenate([crop(nm), np.full((2 * hw, 1, 3), 255, np.uint8), crop(mt)], 1)
    cell = cv2.resize(cell, None, fx=sc, fy=sc, interpolation=cv2.INTER_NEAREST)
    cv2.putText(cell, f"{k}", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 0, 255), 1)
    cells.append(cell)
cols = 6
while len(cells) % cols: cells.append(np.zeros_like(cells[0]))
rows = [np.concatenate([np.pad(c, ((2, 2), (2, 2), (0, 0)), constant_values=255) for c in cells[i:i + cols]], 1) for i in range(0, len(cells), cols)]
cv2.imwrite(out, np.concatenate(rows, 0))
print(len(R), "match;", "shown", [(k, R[k]["x"], R[k]["y"]) + tuple(R[k].get(f) for f in ("Lm", "flags", "kind") if f in R[k]) for k in sel][:60])
