"""wlnets.py <work> : net of every ROM word line (template node) and what drives it"""
import sys, os, json, pickle
from collections import defaultdict
import numpy as np
work = sys.argv[1]
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
cnt = defaultdict(lambda: [0, 0, 0]); drv = defaultdict(list)
for t in nl["transistors"]:
    if t["g"] is not None: cnt[t["g"]][2] += 1
    for k in ("s", "d"):
        if t[k] is not None:
            cnt[t[k]][0 if t["type"] == "n" else 1] += 1
            if t["tile"] != "ROM": drv[t[k]].append((t["type"], round(t["x"]), round(t["y"])))
wl = {}
for i, k in enumerate(D["key"]):
    if isinstance(k, tuple) and len(k) == 3 and k[0] == "ROM" and k[1] == "WL":
        wl[k[2]] = gid.get(int(comp[i]))
bynet = defaultdict(list)
for r, n in wl.items(): bynet[n].append(r)
bad = []
for r in sorted(wl):
    n = wl[r]; c = cnt[n]
    ps = sorted(drv[n])
    flag = ""
    if len(bynet[n]) > 1: flag += f" MERGED{bynet[n]}"
    if c[1] == 0: flag += " NO-P-DRIVER"
    print(f"WL{r:2d} net {n:5d} n {c[0]:2d} p {c[1]:2d} g {c[2]:3d}  p@x {sorted(set(x for ty, x, y in ps if ty == 'p'))[:8]}{flag}")
