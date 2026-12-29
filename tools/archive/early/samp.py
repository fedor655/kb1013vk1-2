import sys, os, json, numpy as np, cv2
work = sys.argv[1]; pts = [tuple(map(int, p.split(','))) for p in sys.argv[2:]]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
cache = {}
for x, y in pts:
    t = next(t for t in tiles if t["core"][0] <= x < t["core"][2] and t["core"][1] <= y < t["core"][3])
    if t["id"] not in cache:
        d = os.path.join(work, "tiles", t["id"])
        nm = cv2.imread(os.path.join(d, "nm.png")); lab = cv2.cvtColor(nm, cv2.COLOR_BGR2LAB)
        z = np.load(os.path.join(d, "labels.npz")); cache[t["id"]] = (nm, lab, z["reg"], z["dnet"] if "dnet" in z else None, list(z.keys()))
    nm, lab, reg, dnet, keys = cache[t["id"]]
    lx, ly = x - t["ox"], y - t["oy"]
    b = nm[ly-1:ly+2, lx-1:lx+2].reshape(-1, 3).mean(0); l = lab[ly-1:ly+2, lx-1:lx+2].reshape(-1, 3).mean(0)
    r = reg[ly, lx]
    print(f"{t['id']} ({x},{y}) BGR {b.round()} LAB {l.round()} reg {r} dnet {dnet[r] if dnet is not None and r < len(dnet) else '-'}")
print(keys)
