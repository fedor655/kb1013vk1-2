"""ramcheck.py <work> : how the RAM template lines landed in the chip netlist"""
import sys, json, pickle, os
from collections import defaultdict, Counter
import numpy as np
work = sys.argv[1]
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
key = D["key"]
# template net name -> chip net id
tnet = {}
for i, k in enumerate(key):
    if isinstance(k, tuple) and k and k[0] == "RAM":
        tnet[k[1]] = gid.get(int(comp[i]))
by_net = defaultdict(list)
for nm, n in tnet.items(): by_net[n].append(nm)
T = nl["transistors"]
use = defaultdict(lambda: {"g": [], "sd": []})
for t in T:
    if t["tile"] == "RAM": continue
    if t["g"] is not None: use[t["g"]]["g"].append(t)
    for k in ("s", "d"):
        if t[k] is not None: use[t[k]]["sd"].append(t)
ram_use = defaultdict(Counter)
for t in T:
    if t["tile"] != "RAM": continue
    for k in ("g", "s", "d"):
        if t[k] is not None: ram_use[t[k]][k] += 1
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}

def show(nm):
    n = tnet.get(nm)
    if n is None: return f"{nm:8s} -> (none)"
    u = use[n]; others = [x for x in by_net[n] if x != nm]
    xs = [t["x"] for t in u["g"] + u["sd"]]; ys = [t["y"] for t in u["g"] + u["sd"]]
    where = f"x {min(xs):.0f}..{max(xs):.0f} y {min(ys):.0f}..{max(ys):.0f}" if xs else ""
    return (f"{nm:8s} -> net {n:6d} {names.get(n, ''):4s} ram {dict(ram_use[n])} periph g{len(u['g'])} sd{len(u['sd'])} {where}"
            + (f"  MERGED with {others[:6]}{'...' if len(others) > 6 else ''}" if others else ""))

groups = [[f"RL1.{r}" for r in range(13)], [f"RL2.{r}" for r in range(13)], ["XN", "XP", "RNS"],
          [f"BL{b}" for b in range(20)], ["VDD", "VSS"]]
for gr in groups:
    for nm in gr: print(show(nm))
    print()
merged = {n: v for n, v in by_net.items() if len(v) > 1 and not all(x.startswith(("Q", "N", "P")) for x in v)}
print("merged template nets:", len(merged))
for n, v in list(merged.items())[:30]: print("  ", n, names.get(n, ""), sorted(v)[:12])
# internal cell nets that touch anything outside the RAM (should not)
leak = [(nm, n) for nm, n in tnet.items() if nm[:1] in "QNP" and nm not in ("XP",) and (use[n]["g"] or use[n]["sd"])]
print("cell-internal nets touching the periphery:", len(leak), leak[:10])

probs = [p for p in nl.get("problems", []) if p.startswith(("ram", "info: RAM", "info: ram"))]
print(chr(10).join(probs[:80]))
