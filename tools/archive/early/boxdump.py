"""boxdump.py <netlist> x0 x1 y0 y1 : every transistor inside the box with its nets (net summary: gate/p/n counts, extent)."""
import sys, json
from collections import Counter, defaultdict
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
x0, x1, y0, y1 = map(float, sys.argv[2:6])
g = Counter(); sd = Counter(); pos = defaultdict(list)
for t in T:
    if t["g"] is not None: g[t["g"]] += 1; pos[t["g"]].append((t["x"], t["y"]))
    for k in ("s", "d"):
        if t[k] is not None: sd[(t[k], t["type"])] += 1; pos[t[k]].append((t["x"], t["y"]))
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
def summ(n):
    if n is None: return "None"
    if n in names: return names[n]
    P = pos.get(n) or [(0, 0)]; X = [a for a, b in P]; Y = [b for a, b in P]
    return f"{n}[g{g.get(n,0)} p{sd.get((n,'p'),0)} n{sd.get((n,'n'),0)} {min(X):.0f}..{max(X):.0f},{min(Y):.0f}..{max(Y):.0f}]"
for t in sorted((t for t in T if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1), key=lambda t: (t["y"], t["x"])):
    print(f"{t['type']} #{t['id']} ({t['x']:.1f},{t['y']:.1f}) G {summ(t['g'])}  S {summ(t['s'])}  D {summ(t['d'])}")
