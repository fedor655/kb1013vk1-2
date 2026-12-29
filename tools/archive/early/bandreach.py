"""bandreach.py <netlist> [snap.npz]: from every decoder chain top (p with gate on the top row r1, y 4220..4245) walk the
routing band (y 3380..4205): through every p whose window is in the band (all taken as ON).  Report the nets reached
that have gates in the cell row (y 3190..3480) or a predischarge n there, and the band p gates used on the way
(with their values per sub-phase from the snapshot, if given)."""
import sys, json, collections
import numpy as np
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
val = None
if len(sys.argv) > 2:
    z = np.load(sys.argv[2]); ix = {int(n): i for i, n in enumerate(z["nets"])}; s = z["snaps"]
    def val(n):
        if n not in ix: return "?"
        v = s[:, :, ix[n]]
        return "".join(("X" if (v[:, j] >= 2).any() else str(int(v[:, j][0])) if v[:, j].std() == 0 else "~") for j in range(v.shape[1]))
gl = collections.defaultdict(list); sl = collections.defaultdict(list)
for t in T:
    gl[t["g"]].append(t)
    for k in ("s", "d"): sl[t[k]].append(t)
def inband(t): return 3380 <= t["y"] <= 4205 and 2400 <= t["x"] <= 7100
def cellrow(t): return 3190 <= t["y"] <= 3480 and 2400 <= t["x"] <= 7100
r1 = collections.Counter(t["g"] for t in T if t["type"] == "p" and 4220 <= t["y"] <= 4245 and 2500 < t["x"] < 7000).most_common(1)[0][0]
tops = [t for t in T if t["type"] == "p" and t["g"] == r1 and 4220 <= t["y"] <= 4245]
tops.sort(key=lambda t: t["x"])
rails = {k for k, v in names.items() if v in ("VDD", "VSS")}
for t in tops:
    a, b = t["s"], t["d"]
    # the top node: the side whose other devices are above the row (or fewer devices below)
    def below(n): return sum(1 for u in sl[n] if u is not t and u["y"] > 4245)
    top = a if below(a) <= below(b) else b
    seen = {top}; fr = [top]; via = []
    while fr:
        nf = []
        for n in fr:
            for u in sl[n]:
                if u["type"] != "p" or not inband(u): continue
                o = u["d"] if u["s"] == n else u["s"]
                if o in rails or o in seen: continue
                seen.add(o); nf.append(o); via.append((u["g"], round(u["x"]), round(u["y"])))
        fr = nf
    dest = []
    for n in seen:
        g = [u for u in gl[n] if cellrow(u)]
        pre = [u for u in sl[n] if u["type"] == "n" and cellrow(u) and (u["s"] in rails or u["d"] in rails)]
        if g or pre: dest.append((n, len(g), len(pre)))
    gates = sorted({g for g, x, y in via})
    gv = " ".join(f"{g}:{val(g)}" for g in gates) if val else " ".join(map(str, gates))
    print(f"x {t['x']:7.1f} top {top:5d}: {len(seen):2d} nets; cell-row dest {dest}; via gates {gv}")
