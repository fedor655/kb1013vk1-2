"""undr.py <nl.json> [min_gates] : undriven gate nets (no S/D terminal, not named), largest first, with the
bounding box of their gates and the tiles involved; then a coarse map (1000 px cells) of undriven gates."""
import sys, json
from collections import Counter, defaultdict
nl = json.load(open(sys.argv[1])); mg = int(sys.argv[2]) if len(sys.argv) > 2 else 4
T = nl["transistors"]
named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
sd = Counter()
for t in T:
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]] += 1
G = defaultdict(list)
for t in T:
    if t["g"] is not None and t["g"] not in sd and t["g"] not in named: G[t["g"]].append(t)
rows = sorted(G.items(), key=lambda kv: -len(kv[1]))
print("undriven nets", len(rows), "gates", sum(len(v) for v in G.values()))
for n, ts in rows:
    if len(ts) < mg: break
    xs = [t["x"] for t in ts]; ys = [t["y"] for t in ts]
    ty = Counter(t["type"] for t in ts); tl = Counter(str(t["tile"]) for t in ts)
    print(f"net {n:6d} gates {len(ts):4d} p {ty['p']:3d} n {ty['n']:3d} bbox ({min(xs):.0f},{min(ys):.0f})-({max(xs):.0f},{max(ys):.0f}) tiles {dict(tl.most_common(4))}")
grid = Counter()
for n, ts in G.items():
    for t in ts: grid[(int(t["y"]) // 1000, int(t["x"]) // 1000)] += 1
print("map (rows y/1000, cols x/1000):")
for r in range(8):
    print(f"{r}: " + " ".join(f"{grid.get((r, c), 0):4d}" for c in range(10)))
