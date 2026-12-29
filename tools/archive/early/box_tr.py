"""box_tr.py <nl.json> x0 y0 x1 y1 : transistors in a box with their nets (name, gates, p / n S-D counts, bbox)"""
import sys, json
from collections import Counter, defaultdict
nl = json.load(open(sys.argv[1])); x0, y0, x1, y1 = map(float, sys.argv[2:6])
T = nl["transistors"]
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
g = Counter(); sdt = defaultdict(Counter); bb = {}
for t in T:
    for k in ("g", "s", "d"):
        n = t[k]
        if n is None: continue
        if k == "g": g[n] += 1
        else: sdt[n][t["type"]] += 1
        b = bb.setdefault(n, [1e9, 1e9, -1e9, -1e9])
        b[0] = min(b[0], t["x"]); b[1] = min(b[1], t["y"]); b[2] = max(b[2], t["x"]); b[3] = max(b[3], t["y"])
def d(n):
    if n is None: return "None"
    b = bb[n]
    return (f"{n}{'(' + names[n] + ')' if n in names else ''}[g{g.get(n, 0)} p{sdt[n]['p']} n{sdt[n]['n']} "
            f"x{b[0]:.0f}..{b[2]:.0f} y{b[1]:.0f}..{b[3]:.0f}]")
for t in sorted(T, key=lambda t: (round(t["y"] / 6), t["x"])):
    if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1:
        print(t["id"], t["type"], (t["x"], t["y"]), t["tile"], "G", d(t["g"]), "S", d(t["s"]), "D", d(t["d"]))
