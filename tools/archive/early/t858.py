import sys, json
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
sys.path.append(r"D:/kb1013-work/dbg")
import swsim2, globs
nl = json.load(open(sys.argv[1]))
watch = [int(x) for x in sys.argv[2:]]
G = globs.ids(nl)
GROUPS = {"A": G["A"] + G.get("A2", []), "B": G["B"], "nB": G["b1"] + G["b2"], "R": G["R"], "P": G["P"], "S": G["S"]}
c = swsim2.Chip(nl)
T = c.T
byid = {}
for t in nl["transistors"]: byid[t["id"]] = t
for w in watch:
    tt = [t for t in T if w in (t["s"], t["d"])]
    print(w, "S/D transistors in sim:", [(t["type"], t["x"], t["y"], t["g"], t["s"], t["d"]) for t in tt])
for cyc in range(3):
    for j, sp in enumerate("BSP/ABSP/SP/ARP/A/A".split("/")):
        for g in ("A", "B", "R", "P", "S"):
            for n in GROUPS[g]: c.drive(n, 1 if g in sp else 0)
        for n in GROUPS["nB"]: c.drive(n, 0 if "B" in sp else 1)
        c.settle(600)
        print(cyc, j + 1, sp, {w: c.get(w) for w in watch}, "iter", c.iterations())
