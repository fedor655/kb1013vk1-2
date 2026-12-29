"""gensim.py <netlist> [halves=40] [warm=16] [hold=NET:V,..] [force3604=1] [show=1] [out=file.json]
Clock generator simulation: drive the oscillator line K (the T-FF input, found as the gate of the p at (8632.5,6730.5))
with a square wave, one settle per half period, everything else free.  Prints the key clocks per half period and,
after `warm` half periods, groups every net whose value repeats with period 4 half periods (= one instruction cycle:
quarters K=1/Q, K=0, K=1/Q', K=0) by its 4-quarter pattern."""
import sys, os, json, collections, math
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import numpy as np
import swsim2

a = sys.argv[1:]
nl = json.load(open(a[0]))
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
T = nl["transistors"]
name = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}


def at(x, y, key, r=2.0, typ=None, other_than=()):
    best = None
    for t in T:
        if typ and t["type"] != typ: continue
        d = math.hypot(t["x"] - x, t["y"] - y)
        if d <= r and (best is None or d < best[0]): best = (d, t)
    if best is None: raise SystemExit(f"no transistor at ({x},{y})")
    t = best[1]
    if key in ("g", "s", "d"): return t[key]
    if key == "sd":                       # the S/D that is not a rail / not in other_than
        o = [n for n in (t["s"], t["d"]) if name.get(n) not in ("VDD", "VSS") and n not in other_than]
        return o[0]


N = {}
N["K"] = at(8632.5, 6730.5, "g")
N["Q"] = at(8758.5, 6915.5, "g")          # 4332 (S = Q)
N["Qm"] = at(8785.0, 6800.0, "g")         # 4330 (master copy)
N["S"] = at(8834.5, 5955, "sd")
N["R"] = at(8877, 5850, "sd")
N["B"] = at(8948, 5830, "sd")
N["en"] = at(8620.0, 5238.5, "sd")        # 3604
N["Y"] = at(8514.5, 6519.5, "sd")         # NOT 4159
N["M"] = at(8584.5, 6520.0, "sd")         # NOT 4161
N["A"] = at(8600.5, 1289.5, "g")
N["b1"] = at(8622.5, 1400.0, "g")
N["3505"] = at(8667, 4497, "g")
N["l401"] = at(7934.0, 6417.5, "sd")
print("nets:", N)
gcount = collections.Counter(t["g"] for t in T)
capg = float(opt.get("capg", 0.25)); capi = float(opt.get("capi", 0.2))
cap = {n: (1.0 + capg * gcount[n]) if gcount.get(n) else capi for t in T for n in (t["s"], t["d"], t["g"])}
c = swsim2.Chip(nl, cap=cap)
for kv in filter(None, opt.get("hold", "").split(",")):
    n, v = kv.split(":"); c.drive(int(n), int(v))
if opt.get("force3604", "0") == "1": c.drive(N["en"], 1)
halves = int(opt.get("halves", 40)); warm = int(opt.get("warm", 16))
keys = list(N)
hist = []
print("half  " + " ".join(f"{k:>4}" for k in keys) + "  ok iters")
for h in range(halves):
    k = 1 if h % 2 == 0 else 0
    c.drive(N["K"], k)
    ok = c.settle(int(opt.get("iters", 3000)))
    st = c.state().copy()
    hist.append(st)
    if opt.get("show", "1") == "1":
        print(f"{h:4d}  " + " ".join(f"{c.get(N[x]):>4}" for x in keys) + f"  {int(ok)} {c.iterations()}")
H = np.array(hist[warm:])                  # (h, nets)
L = (H.shape[0] // 4) * 4
H = H[:L]
per = np.all(H[4:] == H[:-4], axis=0) if L >= 8 else np.ones(H.shape[1], bool)
pat = H[:4].T                              # nets x 4
const = np.all(pat == pat[:, :1], axis=1)
groups = collections.defaultdict(list)
for i in np.nonzero(per & ~const)[0]:
    groups["".join(map(str, pat[i]))].append(int(c.net[i]))
nonper = np.nonzero(~per)[0]
print(f"\nperiodic non-constant nets: {sum(len(v) for v in groups.values())}, non-periodic: {len(nonper)}")
inv = {v: k for k, v in N.items()}
for p, ns in sorted(groups.items(), key=lambda kv: -len(kv[1])):
    lab = [f"{n}({inv[n]})" if n in inv else str(n) for n in ns]
    print(f"  {p}: {len(ns):4d}  " + " ".join(lab[:30]) + (" ..." if len(ns) > 30 else ""))
if "out" in opt:
    json.dump({"N": N, "groups": groups, "nonper": [int(c.net[i]) for i in nonper]}, open(opt["out"], "w"))
