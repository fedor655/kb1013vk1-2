"""typecheck.py <work> [r=15] [netlist=chip_netlist.json] [out=typecheck.json]: every transistor's type against the
colour of the diffusion around it: pure n+ (pixel class 2) and pure p+ (class 4) pixels in a (2r+1)^2 box at the gate
centre.  Lists the transistors whose type is the minority colour of their box (share of the other colour >= 0.7)."""
import sys, os, json, collections
import numpy as np, cv2
work = sys.argv[1]; opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
r = int(opt.get("r", 15))
nl = json.load(open(os.path.join(work, opt.get("netlist", "chip_netlist.json"))))
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
T = nl["transistors"]
res = []
for t in tiles:
    cx0, cy0, cx1, cy1 = t["core"]
    mine = [i for i, q in enumerate(T) if cx0 <= q["x"] < cx1 and cy0 <= q["y"] < cy1]
    if not mine: continue
    pc = np.load(os.path.join(work, "tiles", t["id"], "labels.npz"))["pc"]
    In = cv2.integral((pc == 2).astype(np.uint8)); Ip = cv2.integral((pc == 4).astype(np.uint8))
    H, W = pc.shape
    for i in mine:
        q = T[i]; x, y = int(round(q["x"] - t["ox"])), int(round(q["y"] - t["oy"]))
        a, b, c, d = max(0, x - r), max(0, y - r), min(W, x + r + 1), min(H, y + r + 1)
        nn = int(In[d, c] - In[b, c] - In[d, a] + In[b, a]); pp = int(Ip[d, c] - Ip[b, c] - Ip[d, a] + Ip[b, a])
        res.append((i, nn, pp))
st = collections.Counter(); bad = []
for i, nn, pp in res:
    q = T[i]; tot = nn + pp
    if tot < 30: st["few"] += 1; continue
    fo = (pp if q["type"] == "n" else nn) / tot
    if fo >= 0.7: bad.append((q["x"], q["y"], q["type"], nn, pp, q.get("src", "")))
    st[q["type"] + (" other>=0.7" if fo >= 0.7 else " ok")] += 1
print(dict(st))
print(len(bad), "transistors typed against the colour around them")
grid = collections.Counter((int(b[0] // 500) * 500, int(b[1] // 500) * 500) for b in bad)
print("by 500-px cell:", " ".join(f"{x},{y}:{n}" for (x, y), n in sorted(grid.items(), key=lambda kv: -kv[1])[:30]))
for b in sorted(bad, key=lambda b: (b[1], b[0]))[:int(opt.get("show", 50))]: print("  ", b)
json.dump([dict(x=b[0], y=b[1], type=b[2], n=b[3], p=b[4]) for b in bad], open(opt.get("out", "typecheck.json"), "w"))
