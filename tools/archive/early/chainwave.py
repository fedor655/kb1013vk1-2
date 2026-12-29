"""chainwave.py <netlist> <snap.npz> x0,y0,x1,y1 : transistors in the box with their nets' per-sub-phase waveforms
(fraction of cycles at 1, X = undefined share)"""
import sys, json, numpy as np
nl = json.load(open(sys.argv[1])); z = np.load(sys.argv[2])
snaps, nets = z["snaps"], z["nets"]; idx = {int(n): i for i, n in enumerate(nets)}
x0, y0, x1, y1 = map(float, sys.argv[3].split(","))
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
def wave(n):
    if n is None: return "None"
    if n not in idx: return f"{n}{'(' + names[n] + ')' if n in names else ''}:--"
    s = snaps[:, :, idx[n]]
    w = "".join(("1" if (s[:, j] == 1).mean() > 0.97 else "0" if (s[:, j] == 0).mean() > 0.97 else
                 "x" if (s[:, j] > 1).mean() > 0.5 else "~") for j in range(s.shape[1]))
    return f"{n}{'(' + names[n] + ')' if n in names else ''}:{w}"
for t in sorted(nl["transistors"], key=lambda t: (t["x"], t["y"])):
    if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1:
        print(f"{t['type']} ({t['x']},{t['y']}) {t['orient']}  g {wave(t['g'])}  s {wave(t['s'])}  d {wave(t['d'])}  {t['tile']}")
