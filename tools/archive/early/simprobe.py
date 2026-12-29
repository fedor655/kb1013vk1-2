"""simprobe.py <netlist> <scheme> <cycles> label=NET ... [hold=NET:V,..] : values of the given nets at the end of
every sub-phase (clock groups as in clocksim.py)"""
import sys, os, json
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import swsim2, globs
a = sys.argv[1:]; nl = json.load(open(a[0])); scheme = a[1]; cycles = int(a[2])
probes = []; hold = []
for x in a[3:]:
    k, v = x.split("=", 1)
    if k == "hold": hold = [tuple(int(z) for z in kv.split(":")) for kv in v.split(",")]
    else: probes.append((k, int(v)))
G = globs.ids(nl)
GROUPS = {"A": G["A"] + G.get("A2", []), "B": G["B"], "R": G["R"], "P": G["P"], "S": G["S"]}
c = swsim2.Chip(nl)
for n, v in hold: c.drive(n, v)
phases = scheme.split("/")
print("phase   " + " ".join(f"{p:>5s}" for p in phases * 1))
for cyc in range(cycles):
    rows = {lab: [] for lab, _ in probes}
    for sp in phases:
        for g, L in GROUPS.items():
            for n in L: c.drive(n, 1 if g in sp else 0)
        nb = 0 if "n" in sp else (1 if "N" in sp else (0 if "B" in sp else 1))
        for n in G["b1"] + G["b2"]: c.drive(n, nb)
        c.settle(20000)
        for lab, n in probes:
            v = c.get(n); rows[lab].append("?" if v is None else str(v))
    print(f"-- cycle {cyc}")
    for lab, n in probes: print(f"  {lab:>8s} {n:5d} " + " ".join(f"{v:>5s}" for v in rows[lab]))
