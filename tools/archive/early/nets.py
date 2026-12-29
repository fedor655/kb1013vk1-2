"""nets.py <netlist> NET... : every transistor terminal on each net (type(x,y) role gate->other S/D), globals labelled."""
import sys, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
import os; sys.path.append(os.path.dirname(os.path.abspath(__file__))); import globs; GL = globs.resolve(nl)
def lab(n):
    if n in GL: return GL[n]
    if nm.get(n) in ("VDD", "VSS"): return nm[n][:1] + nm[n][-1]
    return str(n)
by = collections.defaultdict(list)
for t in T:
    by[t["g"]].append(("g", t)); by[t["s"]].append(("s", t)); by[t["d"]].append(("d", t))
for a in sys.argv[2:]:
    n = int(a); L = by[n]
    gs = [t for r, t in L if r == "g"]; sds = [t for r, t in L if r != "g"]
    print(f"{lab(n)}: {len(gs)} gates, {len(sds)} S/D")
    for t in sds:
        o = t["d"] if t["s"] == n else t["s"]
        print(f"   sd {t['type']}({t['x']:.0f},{t['y']:.0f}) g={lab(t['g'])} -> {lab(o)}")
    if len(gs) <= 12:
        for t in gs: print(f"   g  {t['type']}({t['x']:.0f},{t['y']:.0f}) {lab(t['s'])}<->{lab(t['d'])}")
    else:
        print("   gates x %.0f..%.0f y %.0f..%.0f" % (min(t['x'] for t in gs), max(t['x'] for t in gs), min(t['y'] for t in gs), max(t['y'] for t in gs)))
