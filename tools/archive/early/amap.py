"""amap.py <work> M|D x0 y0 x1 y1 [step] : ASCII map of sub-piece labels (one tile)"""
import sys, os, json
import numpy as np
work, L = sys.argv[1], sys.argv[2]; x0, y0, x1, y1 = map(int, sys.argv[3:7]); st = int(sys.argv[7]) if len(sys.argv) > 7 else 2
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
t = next(t for t in tiles if t["ox"] <= x0 and t["oy"] <= y0 and x1 <= t["ox"] + t["size"] and y1 <= t["oy"] + t["size"])
z = np.load(os.path.join(work, "tiles", t["id"], "sub.npz")); a = z["smreg"] if L == "M" else z["sreg"]
sub = a[y0 - t["oy"]:y1 - t["oy"]:st, x0 - t["ox"]:x1 - t["ox"]:st]
ids = sorted(set(sub.ravel().tolist()) - {0})
al = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789@#$%&*+=?"
sym = {v: al[i % len(al)] for i, v in enumerate(ids)}
print(t["id"], {sym[v]: v for v in ids})
print("      " + "".join(str((x0 + i * st) // 10 % 10) if (x0 + i * st) % 10 < st else " " for i in range(sub.shape[1])))
for r, row in enumerate(sub): print(f"{y0 + st * r:5d} " + "".join(sym.get(v, ".") for v in row))
