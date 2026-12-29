"""sample_bad.py <work> kind N seed -> prints sheet args 'x,y,net' for undriven gates (kind=g) or dangling S/D (kind=d)"""
import sys, os, json, random
from collections import defaultdict
work, kind, N, seed = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
T = nl["transistors"]
sd = defaultdict(int); g = defaultdict(int)
for t in T:
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]] += 1
    if t["g"] is not None: g[t["g"]] += 1
named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
isrom = lambda t: str(t.get("tile", "")).startswith("ROM")
out = []
if kind == "g":
    c = [t for t in T if not isrom(t) and t["g"] is not None and not sd[t["g"]] and t["g"] not in named]
    random.seed(seed)
    for t in random.sample(c, N): out.append(f"{int(t['x'])},{int(t['y'])},{t['g']}")
else:
    c = [(t, k) for t in T if not isrom(t) for k in ("s", "d") if t[k] is not None and sd[t[k]] == 1 and not g[t[k]] and t[k] not in named]
    random.seed(seed)
    for t, k in random.sample(c, N): out.append(f"{int(t['x'])},{int(t['y'])},{t[k]}")
print(" ".join(out))
