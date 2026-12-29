"""ccc.py <netlist> x0 y0 x1 y1 [rails=n1,n2,...] [min=1]: channel-connected components of the transistors in a box
(S/D nets joined, rails excluded: nets named VDD/VSS plus the given ones).  For each component: its transistors
(type gate: s-d, position) and its nets with their gate fan-out (all of the chip) and S/D count outside the box."""
import sys, json, collections
a = sys.argv[1:]; nl = json.load(open(a[0])); x0, y0, x1, y1 = map(float, a[1:5])
opt = dict(v.split("=", 1) for v in a[5:] if "=" in v)
T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
rails = {n for n, v in names.items() if v in ("VDD", "VSS")} | {int(v) for v in opt.get("rails", "").split(",") if v}
nm = lambda n: names.get(n, str(n)) + ("*" if n in rails and n not in names else "")
inb = [t for t in T if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1]
gcount = collections.Counter(t["g"] for t in T)
sdall = collections.Counter(); 
for t in T: sdall[t["s"]] += 1; sdall[t["d"]] += 1
sdin = collections.Counter()
for t in inb: sdin[t["s"]] += 1; sdin[t["d"]] += 1
par = {}
def f(x):
    while par.setdefault(x, x) != x: par[x] = par[par[x]]; x = par[x]
    return x
for t in inb:
    s, d = t["s"], t["d"]
    if s in rails or d in rails or s is None or d is None: 
        for n in (s, d):
            if n not in rails and n is not None: f(n)
        continue
    par[f(s)] = f(d)
comp = collections.defaultdict(list)
for t in inb:
    k = next((f(n) for n in (t["s"], t["d"]) if n not in rails and n is not None), None)
    comp[k].append(t)
out = []
for k, ts in comp.items():
    nets = sorted({n for t in ts for n in (t["s"], t["d"]) if n not in rails and n is not None})
    out.append((min(t["y"] for t in ts), min(t["x"] for t in ts), ts, nets))
mn = int(opt.get("min", 1))
for y, x, ts, nets in sorted(out):
    if len(ts) < mn: continue
    print(f"-- CCC at ({x:.0f},{y:.0f}): {len(ts)} tr")
    for t in sorted(ts, key=lambda t: (t["type"], t["y"], t["x"])):
        print(f"     {t['type']} g={nm(t['g'])}: {nm(t['s'])} - {nm(t['d'])}   ({t['x']},{t['y']})")
    print("     nets: " + ", ".join(f"{n}[g{gcount[n]} sd{sdall[n]}{'' if sdall[n] == sdin[n] else ' out' + str(sdall[n] - sdin[n])}]" for n in nets))
