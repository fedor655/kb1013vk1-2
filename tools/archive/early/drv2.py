"""drv.py <work> <net> [depth] : the transistors whose S/D touch <net>, with their gate nets and other S/D,
then recursively the drivers of those gate nets (depth levels). Net summary: g/p/n counts and extent."""
import sys, os, json
from collections import Counter, defaultdict
work, net0 = sys.argv[1], int(sys.argv[2]); depth = int(sys.argv[3]) if len(sys.argv) > 3 else 2
nl = json.load(open(work if work.endswith(".json") else os.path.join(work, "chip_netlist.json"))); T = nl["transistors"]
g = Counter(); sd = Counter(); bysd = defaultdict(list); pos = defaultdict(list)
for t in T:
    if t["g"] is not None: g[t["g"]] += 1; pos[t["g"]].append((t["x"], t["y"]))
    for k in ("s", "d"):
        if t[k] is not None: sd[(t[k], t["type"])] += 1; bysd[t[k]].append(t); pos[t[k]].append((t["x"], t["y"]))
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
def summ(n):
    if n is None: return "None"
    if n in names: return names[n]
    P = pos.get(n) or [(0, 0)]
    X = [a for a, b in P]; Y = [b for a, b in P]
    return f"{n}[g{g.get(n,0)} p{sd.get((n,'p'),0)} n{sd.get((n,'n'),0)} x{min(X):.0f}..{max(X):.0f} y{min(Y):.0f}..{max(Y):.0f}]"
seen = set()
def go(n, lev, ind):
    if n in seen or n is None or n in names: return
    seen.add(n)
    print(" " * ind + "NET " + summ(n))
    for t in bysd.get(n, [])[:12]:
        o = t["d"] if t["s"] == n else t["s"]
        print(" " * ind + f"  {t['type']} #{t['id']} ({t['x']:.0f},{t['y']:.0f}) G {summ(t['g'])}  other {summ(o)}")
    if lev < depth:
        for t in bysd.get(n, [])[:12]:
            go(t["g"], lev + 1, ind + 4)
go(net0, 0, 0)
