"""boxtr.py <netlist> x0 y0 x1 y1 : transistors in a box sorted by y, x with g/s/d nets and their (g, sd) counts and bbox span."""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
x0, y0, x1, y1 = map(float, sys.argv[2:6])
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
g, sd = collections.Counter(), collections.Counter()
ext = {}
for t in T:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1
    for n in (t["g"], t["s"], t["d"]):
        e = ext.get(n)
        ext[n] = (t["x"], t["y"], t["x"], t["y"]) if e is None else (min(e[0], t["x"]), min(e[1], t["y"]), max(e[2], t["x"]), max(e[3], t["y"]))
def lab(n):
    if n in names: return names[n]
    e = ext[n]
    return f"{n}[{g[n]}/{sd[n]}]"
sel = [t for t in T if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1]
for t in sorted(sel, key=lambda t: (round(t["y"] / 6), t["x"])):
    print(f"{t['type']} {t['orient'] if 'orient' in t else ''} ({t['x']:.1f},{t['y']:.1f})  g={lab(t['g']):14s} s={lab(t['s']):14s} d={lab(t['d'])}")
print(len(sel), "transistors")
