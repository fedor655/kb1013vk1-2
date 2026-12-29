"""dangsamp.py <netlist.json> N seed : random dangling S/D terminals outside ROM/RAM -> 'x,y,label' list"""
import sys, json, random
from collections import defaultdict
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; N = int(sys.argv[2]); random.seed(int(sys.argv[3]))
sd = defaultdict(int); g = defaultdict(int)
for t in T:
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]] += 1
    if t["g"] is not None: g[t["g"]] += 1
named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
def logic(t):
    if str(t.get("tile", "")).startswith(("ROM", "RAM")): return False
    return not (2600 <= t["x"] < 6900 and 1400 <= t["y"] < 3000)
out = []
for t in T:
    if not logic(t): continue
    for k in ("s", "d"):
        n = t[k]
        if n is not None and sd[n] == 1 and g[n] == 0 and n not in named: out.append((t, k))
print(len(out), file=sys.stderr)
for t, k in random.sample(out, min(N, len(out))):
    print(f"{t['x']:.0f},{t['y']:.0f},{t['type']}{t['orient']}_{k}_n{t[k]}", end=" ")
