"""blockstat.py a.json [b.json]: per die block undriven gates and dangling S/D (non-template transistors)"""
import sys, json
from collections import Counter, defaultdict
B = [("top row", 2400, 7400, 900, 1100), ("RAM", 2600, 6900, 1400, 3000), ("RAM-ROM band", 2600, 7000, 3100, 4700),
     ("ROM periph", 2300, 7000, 4700, 6800), ("PLA right-top", 7400, 9100, 1000, 4000), ("logic right-bot", 7000, 9100, 4800, 7000),
     ("left pads", 1000, 2300, 900, 6800)]
def blk(t):
    for nm, x0, x1, y0, y1 in B:
        if x0 <= t["x"] < x1 and y0 <= t["y"] < y1: return nm
    return "other"
def stat(fn):
    nl = json.load(open(fn)); T = nl["transistors"]
    sd = defaultdict(int); g = defaultdict(int)
    for t in T:
        for k in ("s", "d"):
            if t[k] is not None: sd[t[k]] += 1
        if t["g"] is not None: g[t["g"]] += 1
    named = {int(k) for k, v in nl["nets"].items() if v.get("name")}
    r = defaultdict(Counter)
    for t in T:
        if str(t.get("tile", "")).startswith(("ROM", "RAM")): continue
        c = r[blk(t)]; c["T"] += 1
        c["undrv"] += not (t["g"] is not None and (sd[t["g"]] > 0 or t["g"] in named))
        for k in ("s", "d"):
            n = t[k]
            c["dang"] += n is not None and sd[n] == 1 and g[n] == 0 and n not in named
    return r
rs = [stat(f) for f in sys.argv[1:]]
for b in sorted(rs[0], key=lambda b: -rs[0][b]["T"]):
    print(f"{b:16s}", " | ".join(f"T {r[b]['T']:4d} undriven g {r[b]['undrv']:4d} dangling {r[b]['dang']:4d}" for r in rs))
