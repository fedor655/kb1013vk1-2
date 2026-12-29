"""netat.py <work> L,x,y ... : the chip net under each point (L = M metal / D diffusion) from gnetM / gnetD (mmap),
with the nets' terminal counts from chip_netlist.json."""
import sys, os, json, collections
import numpy as np
work = sys.argv[1]
G = {L: np.load(os.path.join(work, f"gnet{L}.npy"), mmap_mode="r") for L in "MD"}
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
names = {int(k): v.get("name") for k, v in nl["nets"].items()}
c = collections.Counter()
for t in nl["transistors"]:
    c[(t["g"], "g")] += 1; c[(t["s"], "sd")] += 1; c[(t["d"], "sd")] += 1
for a in sys.argv[2:]:
    L, x, y = a.split(","); x, y = int(float(x)), int(float(y))
    n = int(G[L][y, x])
    print(f"{L}({x},{y}): {n} {names.get(n) or ''}  g {c[(n, 'g')]} sd {c[(n, 'sd')]}")
