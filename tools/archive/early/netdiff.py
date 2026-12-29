"""netdiff.py <old netlist> <new netlist> [minsz=1] : nets merged / split between two builds, matched through the
terminals of the transistors at the same place (x, y, type)."""
import sys, json, collections
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
A = json.load(open(a[0])); B = json.load(open(a[1]))
def key(t): return (round(t["x"]), round(t["y"]), t["type"])
ta = {key(t): t for t in A["transistors"]}; tb = {key(t): t for t in B["transistors"]}
na = {int(k): v.get("name") for k, v in A["nets"].items()}; nb = {int(k): v.get("name") for k, v in B["nets"].items()}
fw = collections.defaultdict(collections.Counter); bw = collections.defaultdict(collections.Counter)
pos_a = collections.defaultdict(list)
for k in set(ta) & set(tb):
    for f in ("g", "s", "d"):
        x, y = ta[k][f], tb[k][f]
        if x is None or y is None: continue
        fw[x][y] += 1; bw[y][x] += 1; pos_a[x].append(k[:2])
print(f"transistors: old {len(ta)} new {len(tb)} common {len(set(ta) & set(tb))}; only old {len(set(ta) - set(tb))}, only new {len(set(tb) - set(ta))}")
for k in sorted(set(ta) - set(tb))[:40]: print("  only old", k, ta[k].get("tile"))
for k in sorted(set(tb) - set(ta))[:40]: print("  only new", k, tb[k].get("tile"))
minsz = int(opt.get("minsz", 1))
def bbox(n):
    p = pos_a[n]; xs = [q[0] for q in p]; ys = [q[1] for q in p]
    return f"{len(p)}t x{min(xs)}..{max(xs)} y{min(ys)}..{max(ys)}"
print("merges (one new net from several old ones):")
for y, c in sorted(bw.items(), key=lambda kv: -sum(kv[1].values())):
    big = [x for x, k in c.items() if k >= minsz]
    if len(big) >= 2:
        print(f"  new {y} {nb.get(y) or ''} <- " + "; ".join(f"old {x} {na.get(x) or ''} [{bbox(x)}]" for x in big))
print("splits (one old net into several new ones):")
for x, c in sorted(fw.items(), key=lambda kv: -sum(kv[1].values())):
    big = [y for y, k in c.items() if k >= minsz]
    if len(big) >= 2:
        print(f"  old {x} {na.get(x) or ''} [{bbox(x)}] -> " + ", ".join(f"{y}({c[y]})" for y in big))
