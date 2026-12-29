"""decmat.py <netlist> [box=x0,y0,x1,y1]: the transistors of the decoder matrix in a box: per gate net (rows) and per
S/D net (columns) their count, type and extent."""
import sys, json, collections
import numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
x0, y0, x1, y1 = [float(v) for v in opt.get("box", "2300,4150,7800,4720").split(",")]
inb = [t for t in T if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1]
allg = collections.Counter(t["g"] for t in T); allsd = collections.Counter()
for t in T: allsd[t["s"]] += 1; allsd[t["d"]] += 1
print(f"{len(inb)} transistors in the box: " + str(collections.Counter(t['type'] for t in inb)) + "  tiles " + str(collections.Counter(t.get('tile', '') for t in inb).most_common(6)))
rows = collections.defaultdict(list)
for t in inb: rows[t["g"]].append(t)
print("gate nets (rows), by median y:")
for g, ts in sorted(rows.items(), key=lambda kv: np.median([t["y"] for t in kv[1]])):
    ys = [t["y"] for t in ts]; xs = [t["x"] for t in ts]
    print(f"  {g}{'(' + names[g] + ')' if g in names else ''}: {len(ts)} {''.join(sorted(set(t['type'] for t in ts)))} in box"
          f" (all {allg[g]} g, {allsd[g]} sd)  y {min(ys):.0f}..{max(ys):.0f}  x {min(xs):.0f}..{max(xs):.0f}")
