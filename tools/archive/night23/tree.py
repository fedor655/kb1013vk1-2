"""tree.py nl.json x,y,term depth : drivers of a net, recursively (device places, types, gate nets)"""
import json, sys, math, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; x, y, q = sys.argv[2].split(","); D = int(sys.argv[3]) if len(sys.argv) > 3 else 3
gc = collections.Counter(t["g"] for t in T); by = collections.defaultdict(list)
for t in T:
    for k in {t["s"], t["d"]}: by[k].append(t)
seen = set()
def go(n, lev):
    if lev > D or nm.get(n) in ("VDD", "VSS"): return
    f = "" if n not in seen else " (above)"; print("  " * lev + f"net {n} {nm.get(n, '')} drives {gc[n]} gates, {len(by[n])} S/D{f}")
    if n in seen: return
    seen.add(n)
    if len(by[n]) > 14: print("  " * lev + "  ... big"); return
    for t in by[n]:
        o = t["d"] if t["s"] == n else t["s"]; print("  " * lev + f"  {t['type']} ({t['x']},{t['y']}) gate {t['g']} {nm.get(t['g'], '')} other {o} {nm.get(o, '')} [{t['tile']}]")
    for t in by[n]:
        o = t["d"] if t["s"] == n else t["s"]; go(t["g"], lev + 1)
        if nm.get(o) not in ("VDD", "VSS"): go(o, lev + 1)
if q == "net": go(int(x), 0)
else: t = min(T, key=lambda t: math.hypot(t["x"] - float(x), t["y"] - float(y))); print("device", (t["x"], t["y"]), t["type"]); go(t[q], 0)
