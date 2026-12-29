"""nettrace.py <netlist> net|NAME [depth=2]: transistors on a net (as gate and as S/D) and, recursively, the nets on
the other side of S/D, up to depth"""
import sys, json, collections
nl = json.load(open(sys.argv[1]))
opt = dict(x.split("=", 1) for x in sys.argv[3:] if "=" in x)
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
T = nl["transistors"]
sd = collections.defaultdict(list); gt = collections.defaultdict(list)
for t in T: sd[t["s"]].append(t); sd[t["d"]].append(t); gt[t["g"]].append(t)
def lab(n): return f"{n}<{nm[n]}>" if nm.get(n) else str(n)
start = names.get(sys.argv[2]) if not sys.argv[2].isdigit() else int(sys.argv[2])
depth = int(opt.get("depth", 2)); seen = set()
def show(n, d, ind=""):
    if n in seen or d < 0: return
    seen.add(n)
    gs = gt[n]
    print(f"{ind}{lab(n)}: {len(gs)} gates" + (f" (x {min(t['x'] for t in gs):.0f}..{max(t['x'] for t in gs):.0f}, y {min(t['y'] for t in gs):.0f}..{max(t['y'] for t in gs):.0f})" if gs else "") + f", {len(sd[n])} S/D")
    if n in [names.get("VDD"), names.get("VSS")] or nm.get(n) in ("VDD", "VSS"): return
    for t in sd[n][:24]:
        o = t["d"] if t["s"] == n else t["s"]
        print(f"{ind}  {t['type']} ({t['x']:.0f},{t['y']:.0f}) g {lab(t['g'])} -> {lab(o)}")
    for t in sd[n][:24]:
        o = t["d"] if t["s"] == n else t["s"]
        if len(sd[o]) <= 40: show(o, d - 1, ind + "    ")
show(start, depth)
