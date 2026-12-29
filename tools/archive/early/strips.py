"""strips.py <work> <netlist> [snap.npz] [y=4420] [x0=2450] [x1=6950] : the vertical diffusion strips of the decoder
matrix (runs of gnetD along y), each with: its keys in the matrix (p, rows r-1..r19 by y) and their gate rows, the
other strips they connect to, the enable keys (rows 20..22) to VDD, terminals outside the matrix, sim values."""
import sys, os, json, collections
import numpy as np
w, nlf = sys.argv[1], sys.argv[2]
opt = dict(a.split("=", 1) for a in sys.argv[3:] if "=" in a)
snapf = next((a for a in sys.argv[3:] if a.endswith(".npz")), None)
Y = int(opt.get("y", 4420)); X0, X1 = int(opt.get("x0", 2450)), int(opt.get("x1", 6950))
nl = json.load(open(nlf)); T = nl["transistors"]
nm = {int(k): v.get("name") for k, v in nl["nets"].items()}
gD = np.load(os.path.join(w, "gnetD.npy"), mmap_mode="r")
row = np.asarray(gD[Y, X0:X1 + 1]).tolist()
runs = []
for i, v in enumerate(row):
    if runs and runs[-1][2] == v: runs[-1][1] = i
    else: runs.append([i, i, v])
strips = [(X0 + (a + b) / 2, v, b - a + 1) for a, b, v in runs if v >= 0]
SD = collections.defaultdict(list); G = collections.defaultdict(list)
for t in T:
    G[t["g"]].append(t)
    for k in ("s", "d"): SD[t[k]].append(t)
ROWY = 4205.0; PITCH = 22.75
def rowof(t): return int(round((t["y"] - ROWY - (t["x"] - 3900) * 0.0024) / PITCH))
vals = {}
if snapf:
    z = np.load(snapf); sn, nets = z["snaps"], z["nets"]; idx = {int(n): i for i, n in enumerate(nets)}
    def prof(n):
        if n not in idx: return "?"
        s = sn[:, :, idx[n]]
        return "".join(("1" if (s[:, j] == 1).all() else "0" if (s[:, j] == 0).all() else "v") for j in range(6))
else:
    prof = lambda n: ""
out = []
for x, n, wd in strips:
    keys = [t for t in SD[n] if t["type"] == "p" and 4175 <= t["y"] <= 4650 and X0 <= t["x"] <= X1]
    en = [t for t in SD[n] if 4650 < t["y"] <= 4722 and X0 - 30 <= t["x"] <= X1 + 30]
    rest = [t for t in SD[n] if t not in keys and t not in en]
    other = collections.Counter((t["d"] if t["s"] == n else t["s"]) for t in keys)
    rows = sorted(collections.Counter(rowof(t) for t in keys).items())
    enx = sorted({(t['g'], (t['d'] if t['s'] == n else t['s'])) for t in en})
    rs = " ".join(f"{(t['type'])}({t['x']:.0f},{t['y']:.0f})" for t in rest[:4]) + (f" +{len(rest) - 4}" if len(rest) > 4 else "")
    ys = [t["y"] for t in SD[n]] + [t["y"] for t in G[n]]
    print(f"x {x:7.1f} w{wd:2d} net {n}{'['+nm[n]+']' if nm.get(n) else ''} sim {prof(n)} | keys {len(keys)} rows "
          f"{','.join(str(r) for r, c in rows)} | to {dict(other)} | en {enx} | gates {len(G[n])} | rest {len(rest)}: {rs} | y {min(ys) if ys else 0:.0f}..{max(ys) if ys else 0:.0f}")
