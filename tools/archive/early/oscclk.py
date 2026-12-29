"""oscclk.py <netlist> [iters=600] [long=20000]: drive the clocks as the cosim does, settle with the cosim's cap, then keep
settling and list the nodes that keep toggling (a ring oscillator made by extraction errors)."""
import sys, json, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
sys.path.append(r"D:/kb1013-work/dbg")
import numpy as np
import swsim2, globs
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0]))
G = globs.ids(nl)
GROUPS = {"A": G["A"] + G.get("A2", []), "B": G["B"], "nB": G["b1"] + G["b2"], "R": G["R"], "P": G["P"], "S": G["S"]}
c = swsim2.Chip(nl)
pos = collections.defaultdict(list)
for t in nl["transistors"]:
    for k in ("g", "s", "d"): pos[t[k]].append((t["x"], t["y"], k, t["type"]))
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
for j, sp in enumerate("BSP/ABSP/SP/ARP/A/A".split("/")):
    for g in ("A", "B", "R", "P", "S"):
        for n in GROUPS[g]: c.drive(n, 1 if g in sp else 0)
    for n in GROUPS["nB"]: c.drive(n, 0 if "B" in sp else 1)
    c.settle(int(opt.get("iters", 600)))
    it = c.iterations()
    c.reset_toggles()
    c.settle(int(opt.get("long", 20000)))
    it2 = c.iterations()
    tg = c.toggles()
    act = np.nonzero(tg)[0]
    print(f"sp{j + 1} {sp}: first settle {it} iters, then {it2} more; {len(act)} nodes toggled")
    if j in (0, 1):
        top = act[np.argsort(-tg[act])][:40]
        for i in top:
            n = int(c.net[i]); p = pos[n]
            xs = [q[0] for q in p]; ys = [q[1] for q in p]
            print(f"   net {n}{'(' + names[n] + ')' if n in names else ''} toggles {tg[i]}  terms {len(p)} "
                  f"x {min(xs):.0f}-{max(xs):.0f} y {min(ys):.0f}-{max(ys):.0f}")
