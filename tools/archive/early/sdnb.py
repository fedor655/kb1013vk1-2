"""sdnb.py <netlist> net|name ... : for each net, transistors with S/D on it: type, position, gate (name, gates/sd count), other side."""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
rev = {v: k for k, v in names.items()}
g, sd = collections.Counter(), collections.Counter()
for t in T:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1
def lab(n): return f"{n}{'(' + names[n] + ')' if n in names else ''}[g{g[n]} sd{sd[n]}]"
for a in sys.argv[2:]:
    n = rev[a] if a in rev else int(a)
    lst = [t for t in T if n in (t["s"], t["d"])]
    gl = [t for t in T if t["g"] == n]
    print(f"== {lab(n)}: {len(lst)} S/D, {len(gl)} gates; gates at " + " ".join(f"({t['x']:.0f},{t['y']:.0f})" for t in gl[:12]))
    for t in sorted(lst, key=lambda t: (t["y"], t["x"]))[:40]:
        o = t["d"] if t["s"] == n else t["s"]
        print(f"   {t['type']} ({t['x']:.1f},{t['y']:.1f}) g={lab(t['g'])} other={lab(o)}")
