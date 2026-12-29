"""sdwalk.py <netlist> <snap.npz> <start net> [box=x0,y0,x1,y1] [depth=30] [skip=net,net] : breadth-first walk over
source/drain links from a net (rails and skip nets not entered); each step: transistor, gate wave, nets with waves
(per sub-phase: 1/0 = >= 97 % of cycles, ~ = mixed, x = undefined)"""
import sys, json, collections, numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[3:] if "=" in x)
nl = json.load(open(a[0])); z = np.load(a[1])
snaps, nets = z["snaps"], z["nets"]; idx = {int(n): i for i, n in enumerate(nets)}
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
box = [float(v) for v in opt["box"].split(",")] if "box" in opt else None
skip = {int(v) for v in opt.get("skip", "").split(",") if v}
def wave(n):
    if n is None: return "None"
    nm = f"{n}{'(' + names[n] + ')' if n in names else ''}"
    if n not in idx: return nm + ":--"
    s = snaps[:, :, idx[n]]
    return nm + ":" + "".join(("1" if (s[:, j] == 1).mean() > 0.97 else "0" if (s[:, j] == 0).mean() > 0.97 else
                               "x" if (s[:, j] > 1).mean() > 0.5 else "~") for j in range(s.shape[1]))
by = collections.defaultdict(list)
for t in nl["transistors"]:
    for k in ("s", "d"):
        if t[k] is not None: by[t[k]].append(t)
start = int(a[2]); seen = {start}; q = collections.deque([(start, 0)]); done = set()
print("start", wave(start))
while q:
    n, dep = q.popleft()
    if dep >= int(opt.get("depth", 30)): continue
    for t in by[n]:
        if id(t) in done: continue
        if box and not (box[0] <= t["x"] <= box[2] and box[1] <= t["y"] <= box[3]): continue
        done.add(id(t))
        o = t["d"] if t["s"] == n else t["s"]
        print(f"{'  ' * min(dep, 12)}{t['type']} ({t['x']},{t['y']}) g {wave(t['g'])}: {wave(n)} -> {wave(o)}")
        if o is None or o in seen or o in names or o in skip: continue
        seen.add(o); q.append((o, dep + 1))
