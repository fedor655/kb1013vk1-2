"""netbox.py <work> net [net ...]: metal/diffusion bounding boxes, pixel counts and transistor terminals of nets"""
import sys, os, json, collections
import numpy as np
w = sys.argv[1]
nl = json.load(open(os.path.join(w, "chip_netlist.json")))
T = nl["transistors"]; nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r"); gD = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r")
nets = [int(a) for a in sys.argv[2:]]
H = gM.shape[0]; step = 512
boxes = {n: [None, None, 0, None, None, 0] for n in nets}   # M: (ys, xs, count), D: same
acc = {n: {"M": [10**9, 10**9, -1, -1, 0], "D": [10**9, 10**9, -1, -1, 0]} for n in nets}
for y0 in range(0, H, step):
    for L, arr in (("M", gM), ("D", gD)):
        blk = np.asarray(arr[y0:y0 + step])
        for n in nets:
            ys, xs = np.nonzero(blk == n)
            if len(ys) == 0: continue
            a = acc[n][L]
            a[0] = min(a[0], xs.min()); a[1] = min(a[1], ys.min() + y0); a[2] = max(a[2], xs.max()); a[3] = max(a[3], ys.max() + y0); a[4] += len(ys)
for n in nets:
    g = [t for t in T if t["g"] == n]; sd = [t for t in T if n in (t["s"], t["d"])]
    print(f"net {n} {nm.get(n) or ''}: M box {acc[n]['M'][:4]} px {acc[n]['M'][4]}; D box {acc[n]['D'][:4]} px {acc[n]['D'][4]}; gates {len(g)}; S/D {len(sd)}")
    for t in sd[:10]:
        o = t["d"] if t["s"] == n else t["s"]
        print(f"    S/D {t['type']} ({t['x']:.0f},{t['y']:.0f}) g {t['g']} {nm.get(t['g']) or ''} other {o} {nm.get(o) or ''}")
    if g: print("    gates at", [(t['type'], round(t['x']), round(t['y'])) for t in g[:12]])
