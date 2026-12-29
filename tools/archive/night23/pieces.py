"""pieces.py L x0 y0 x1 y1 [min px] : extracted pieces in a box with their net and extent"""
import sys, json, numpy as np
L = sys.argv[1]; x0, y0, x1, y1 = map(int, sys.argv[2:6]); mn = int(sys.argv[6]) if len(sys.argv) > 6 else 40
gp, gN = np.load(f"gpiece{L}.npy", mmap_mode="r"), np.load(f"gnet{L}.npy", mmap_mode="r"); x1, y1 = min(x1, gN.shape[1]), min(y1, gN.shape[0]); nm = {int(k): v["name"] for k, v in json.load(open("chip_netlist.json"))["nets"].items() if v.get("name")}
q, g = np.asarray(gp[y0:y1, x0:x1]), np.asarray(gN[y0:y1, x0:x1]); r = []
for v in np.unique(q[q > 0]).tolist():
    ys, xs = np.nonzero(q == v)
    if len(xs) < mn: continue
    n = g[ys, xs]; n = n[n >= 0]; k = int(np.bincount(n).argmax()) if len(n) else None; r.append((int(xs.min()) + x0, int(xs.max()) + x0, int(ys.min()) + y0, int(ys.max()) + y0, len(xs), v, k, nm.get(k, "")))
for a in sorted(r): print("x", a[0], a[1], "y", a[2], a[3], "px", a[4], a[5], "net", a[6], a[7])
