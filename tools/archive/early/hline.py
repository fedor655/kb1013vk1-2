"""hline.py <work> layer y0 y1 x0 x1 : runs of the layer mask (any row in y0..y1) along x, with piece labels"""
import sys, os, json
import numpy as np
work = sys.argv[1]; L = sys.argv[2]; Y0, Y1, x0, x1 = map(int, sys.argv[3:7])
slope = float(sys.argv[7]) if len(sys.argv) > 7 else 0.0   # dy/dx, y0/y1 given at x=3085
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
cache = {}
def arr(t):
    if t["id"] not in cache:
        z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz")); cache[t["id"]] = z["smreg"] if L == "M" else z["sreg"]
    return cache[t["id"]]
runs = []; cur = None
for x in range(x0, x1):
    dy = int(round((x - 3085) * slope)); y0, y1 = Y0 + dy, Y1 + dy
    # pick the tile whose core contains (x, mid y)
    ym = (y0 + y1) // 2
    t = next(t for t in tiles if t["core"][0] <= x < t["core"][2] and t["core"][1] <= ym < t["core"][3])
    a = arr(t); col = a[y0 - t["oy"]:y1 - t["oy"] + 1, x - t["ox"]]
    labs = sorted(set(col[col > 0].tolist()))
    key = (t["id"], tuple(labs))
    if cur and cur[2] == key: cur[1] = x
    else:
        if cur: runs.append(cur)
        cur = [x, x, key]
runs.append(cur)
for a, b, (tid, labs) in runs:
    print(f"{a:5d}-{b:5d} {b - a + 1:4d}  {tid} {list(labs) if labs else '-- gap --'}")
