"""rowpairs.py <netlist> [snap.npz] [x0=2400 x1=7100 yn=3255,3300 yp=3345,3400 dx=16]: the CMOS cells of the cell row:
n devices with the window in yn (the n half above the band) and p devices in yp (the p half below), paired by x
(|dx| <= dx).  For each pair: gate nets equal?  output nets equal (the n drain side that is not VSS vs the p drain side
that is not the B/VDD rail)?  Lists the split pairs."""
import sys, json, collections
import numpy as np
a = sys.argv[1:]; opt = dict(x.split("=", 1) for x in a if "=" in x); pos = [x for x in a if "=" not in x]
nl = json.load(open(pos[0])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
val = None
if len(pos) > 1:
    z = np.load(pos[1]); ix = {int(n): i for i, n in enumerate(z["nets"])}; s = z["snaps"]
    def val(n):
        if n in names: return names[n]
        if n not in ix: return "?"
        v = s[:, :, ix[n]]
        return "".join(("X" if (v[:, j] >= 2).any() else str(int(v[0, j])) if v[:, j].std() == 0 else "~") for j in range(6))
x0, x1 = float(opt.get("x0", 2400)), float(opt.get("x1", 7100))
yn = [float(v) for v in opt.get("yn", "3255,3300").split(",")]; yp = [float(v) for v in opt.get("yp", "3345,3400").split(",")]
dxm = float(opt.get("dx", 16))
sdc = collections.Counter()
for t in T: sdc[t["s"]] += 1; sdc[t["d"]] += 1
N = [t for t in T if t["type"] == "n" and x0 <= t["x"] <= x1 and yn[0] <= t["y"] <= yn[1]]
Pp = [t for t in T if t["type"] == "p" and x0 <= t["x"] <= x1 and yp[0] <= t["y"] <= yp[1]]
rails = {k for k, v in names.items() if v in ("VDD", "VSS")}
big = {n for n, c in sdc.items() if c >= 12}          # supply-like nets (B lines etc.)
def outs(t):
    return [n for n in (t["s"], t["d"]) if n not in rails and n not in big]
used = set(); pairs = []
for n_ in sorted(N, key=lambda t: t["x"]):
    c = [p for p in Pp if abs(p["x"] - n_["x"]) <= dxm and id(p) not in used]
    if not c: continue
    p = min(c, key=lambda p: abs(p["x"] - n_["x"])); used.add(id(p))
    pairs.append((n_, p))
ng = no = 0
for n_, p in pairs:
    gs = n_["g"] == p["g"]; on, op = outs(n_), outs(p)
    os_ = bool(set(on) & set(op))
    ng += not gs; no += not os_
    if not gs or not os_:
        f = lambda n: f"{n}[{val(n)}]" if val else str(n)
        print(f"x {n_['x']:7.1f}/{p['x']:7.1f}  gate {'=' if gs else 'SPLIT'} n.g={f(n_['g'])} p.g={f(p['g'])}   out {'=' if os_ else 'SPLIT'} n.out={[f(n) for n in on]} p.out={[f(n) for n in op]}")
print(f"{len(pairs)} n/p pairs in the row: {ng} with split gates, {no} with split outputs")
