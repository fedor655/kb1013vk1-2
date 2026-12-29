"""fanout.py <netlist> net... : the transistors gated by each net (type, position, S and D nets with their counts)."""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
g, sd = collections.Counter(), collections.Counter()
for t in T:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1
def lab(n): return f"{n}{'(' + names[n] + ')' if n in names else ''}[g{g[n]} sd{sd[n]}]"
for a in sys.argv[2:]:
    n = int(a)
    gl = sorted([t for t in T if t["g"] == n], key=lambda t: (t["y"], t["x"]))
    sl = [t for t in T if n in (t["s"], t["d"])]
    print(f"== {lab(n)}: driven by " + "; ".join(f"{t['type']}({t['x']:.0f},{t['y']:.0f}) g={lab(t['g'])} other={lab(t['d'] if t['s'] == n else t['s'])}" for t in sl[:6]))
    for t in gl[:40]:
        print(f"   {t['type']} ({t['x']:.1f},{t['y']:.1f}) s={lab(t['s'])} d={lab(t['d'])}")
