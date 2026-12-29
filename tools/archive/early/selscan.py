"""selscan.py <work>: y of each ROM select line and the metal net runs along that y to the right of the tree"""
import sys, os, json, collections
import numpy as np
w = sys.argv[1]
nl = json.load(open(os.path.join(w, "chip_netlist.json")))
names = {v["name"]: int(k) for k, v in nl["nets"].items() if v.get("name")}
T = nl["transistors"]
gM = np.load(os.path.join(w, "gnetM.npy"), mmap_mode="r")
for k in range(1, 6):
    for s in "tc":
        n = names[f"ROM_L{k}{s}"]
        ys = sorted(t["y"] for t in T if t["g"] == n)
        y = int(round(np.median(ys)))
        row = np.asarray(gM[y - 3:y + 4, 6500:8900])
        # majority over the 7 rows per column
        runs = []; cur = None; x0 = 6500
        for i in range(row.shape[1]):
            col = row[:, i]; col = col[col >= 0]
            v = collections.Counter(col.tolist()).most_common(1)[0][0] if len(col) else -1
            if v != cur:
                if cur is not None: runs.append((x0, 6500 + i - 1, cur))
                cur = v; x0 = 6500 + i
        runs.append((x0, 6500 + row.shape[1] - 1, cur))
        runs = [r for r in runs if r[1] - r[0] >= 3]
        print(f"L{k}{s} net {n} y~{y} (gates y {ys[0]:.0f}..{ys[-1]:.0f}):", " ".join(f"{a}-{b}:{v}" for a, b, v in runs[:14]))
