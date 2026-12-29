"""whopull.py <netlist> <snap.npz> net [depth=3] : the transistors on a net's sources / drains with their gate and
far-side values per sub-phase (1 / 0 / v), walking `depth` levels through the far sides (not through rails)."""
import sys, json, collections
import numpy as np
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
names = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
z = np.load(sys.argv[2]); snaps, nets = z["snaps"], z["nets"]; col = {int(n): i for i, n in enumerate(nets)}
opt = dict(a.split("=", 1) for a in sys.argv[4:] if "=" in a)
SD = collections.defaultdict(list)
for t in T:
    for k in ("s", "d"):
        if t[k] is not None: SD[t[k]].append(t)
def sim(n):
    if n is None or n not in col: return "------"
    v = snaps[:, :, col[n]]
    return "".join("1" if (v[:, j] == 1).all() else "0" if (v[:, j] == 0).all() else "v" for j in range(v.shape[1]))
def nm(n): return f"{n}{'(' + names[n] + ')' if n in names else ''}"
seen = set()
def walk(n, d, ind):
    if n in seen: return
    seen.add(n)
    for t in SD[n]:
        o = t["d"] if t["s"] == n else t["s"]
        print(f"{ind}{t['type']}({t['x']:.0f},{t['y']:.0f}) g {nm(t['g'])} {sim(t['g'])} -> {nm(o)} {sim(o)}")
        if d > 1 and o not in names and o not in seen: walk(o, d - 1, ind + "    ")
n0 = int(sys.argv[3]); print(nm(n0), sim(n0))
walk(n0, int(opt.get("depth", 3)), "  ")
