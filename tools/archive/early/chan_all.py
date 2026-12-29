import sys, os, json, time
sys.path.insert(0, sys.argv[2])
import numpy as np
from chan import tile_channels
work = sys.argv[1]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
tot = 0; t0 = time.time(); per = []
for t in tiles:
    z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz"))
    tr, sreg, oreg, nst = tile_channels(work, t, z["sreg"].copy(), z["oreg"], z["smreg"])
    c = t["core"]
    inc = [r for r in tr if c[0] <= r["x"] + t["ox"] < c[2] and c[1] <= r["y"] + t["oy"] < c[3]]
    per.append((t["id"], nst, len(inc), sum(r["type"] == "n" for r in inc)))
    tot += len(inc)
print(f"total new transistors in cores: {tot}  ({time.time() - t0:.0f} s)")
for p in sorted(per, key=lambda p: -p[2])[:20]: print("  ", p)
