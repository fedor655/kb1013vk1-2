"""pt.py <work> L:x:y [L:x:y ...] : the net under each point (global maps gnetM/gnetD) with a short profile"""
import sys, os, json, collections
import numpy as np
w = sys.argv[1]
nl = json.load(open(os.path.join(w, "chip_netlist.json"))); T = nl["transistors"]
nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r")
gat = collections.defaultdict(list); sd = collections.defaultdict(list)
for t in T:
    gat[t["g"]].append(t); sd[t["s"]].append(t); sd[t["d"]].append(t)
for a in sys.argv[2:]:
    L, x, y = a.split(":"); x, y = int(float(x)), int(float(y))
    arr = gM if L == "M" else gD
    blk = np.asarray(arr[y - 2:y + 3, x - 2:x + 3]).ravel()
    c = collections.Counter(int(v) for v in blk if v >= 0)
    if not c: print(f"{a}: nothing"); continue
    n = c.most_common(1)[0][0]
    g = gat.get(n, []); s = sd.get(n, [])
    xs = [t["x"] for t in g + s]; ys = [t["y"] for t in g + s]
    bb = f"x {min(xs):.0f}..{max(xs):.0f} y {min(ys):.0f}..{max(ys):.0f}" if xs else "no terminals"
    print(f"{a}: net {n} {nm.get(n) or ''} (votes {dict(c)}) gates {len(g)} ({sum(t['type']=='n' for t in g)} n), S/D {len(s)}, {bb}")
