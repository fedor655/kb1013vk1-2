"""osc.py <netlist> [scheme-phase like ARSP] : which nets keep toggling after a long settle (oscillating loops)"""
import sys, os, json, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import numpy as np, swsim2, globs
nl = json.load(open(sys.argv[1])); ph = sys.argv[2] if len(sys.argv) > 2 else "ARSP"
G = globs.ids(nl)
GROUPS = {"A": G["A"] + G.get("A2", []), "B": G["B"], "R": G["R"], "P": G["P"], "S": G["S"]}
c = swsim2.Chip(nl)
for g, L in GROUPS.items():
    for n in L: c.drive(n, 1 if g in ph else 0)
for n in G["b1"] + G["b2"]: c.drive(n, 0 if "B" in ph else 1)
print("settle", c.settle(50000))
c.reset_toggles(); ok = c.settle(5000); tg = c.toggles()
idx = np.nonzero(tg)[0]
print("still settling:", not ok, "toggling nets:", len(idx))
T = nl["transistors"]; pos = collections.defaultdict(list)
for t in T:
    for k in ("g", "s", "d"): pos[t[k]].append((t["x"], t["y"]))
top = sorted(idx, key=lambda i: -tg[i])[:40]
for i in top:
    n = int(c.net[i]); P = pos[n]
    xs = [p[0] for p in P]; ys = [p[1] for p in P]
    print(f"net {n} toggles {tg[i]} terms {len(P)} x {min(xs):.0f}..{max(xs):.0f} y {min(ys):.0f}..{max(ys):.0f}")
