"""regions.py <netlist.json>: logic health per die block (PROGRESS plan)"""
import sys, json
from collections import defaultdict, Counter
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
B = [("top row", 2400, 7400, 900, 1100), ("RAM", 2600, 6900, 1400, 3000), ("RAM-ROM band", 2600, 7000, 3100, 4700),
     ("ROM periph", 2300, 7000, 4700, 6800), ("PLA right-top", 7400, 9100, 1000, 4000), ("logic right-bot", 7000, 9100, 4800, 7000),
     ("left pads", 1000, 2300, 900, 6800)]
def blk(t):
    for nm, x0, x1, y0, y1 in B:
        if x0 <= t["x"] < x1 and y0 <= t["y"] < y1: return nm
    return "other"
sd = defaultdict(int); g = defaultdict(int)
for t in T:
    for k in ("s", "d"):
        if t[k] is not None: sd[t[k]] += 1
    if t["g"] is not None: g[t["g"]] += 1
name = {int(k) for k, v in nl["nets"].items() if v.get("name")}
drv = lambda n: n is not None and (sd[n] > 0 or n in name)
con = lambda n: n is not None and (sd[n] > 1 or g[n] > 0 or n in name)
st = defaultdict(Counter)
for t in T:
    if str(t.get("tile", "")).startswith("ROM"): continue
    b = blk(t); c = st[b]; c["n"] += 1
    c["ok"] += drv(t["g"]) and con(t["s"]) and con(t["d"])
    c["undriven"] += not drv(t["g"]); c["dang"] += (not con(t["s"])) + (not con(t["d"]))
    c[t["type"]] += 1
for b, c in sorted(st.items(), key=lambda kv: -kv[1]["n"]):
    print(f"{b:16s} T {c['n']:5d} (n {c['n'] - c['p']:4d} p {c['p']:4d})  complete {c['ok']:4d} ({100 * c['ok'] / c['n']:4.1f}%)  undriven g {c['undriven']:4d}  dangling S/D {c['dang']:4d}")
