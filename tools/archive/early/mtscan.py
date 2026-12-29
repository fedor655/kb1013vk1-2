"""mtscan.py <work> <netlist> [mingap=3] [maxgap=14] [minrun=6] [near=9] [out=mtscan.json] [box=x0,y0,x1,y1] [show=60]
Missing transistors: along every row (column) of gnetD a diffusion run of net a, a gap of mingap..maxgap px, a run of
net b != a (both runs >= minrun px and of about the same width), with metal over >= 60 % of the gap (the gate line,
one net) and no transistor of the netlist within `near` px of the gap centre.  Groups of adjacent rows (columns) are
merged; the device type is guessed from the other transistors on a and b."""
import sys, os, json, collections
import numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
work = a[0]; nl = json.load(open(a[1])); T = nl["transistors"]
mingap, maxgap, minrun, near = int(opt.get("mingap", 3)), int(opt.get("maxgap", 14)), int(opt.get("minrun", 6)), float(opt.get("near", 9))
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); D = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
H, W = D.shape
box = [int(v) for v in opt["box"].split(",")] if "box" in opt else [0, 0, W, H]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
g, sd = collections.Counter(), collections.Counter()
ty = collections.defaultdict(collections.Counter)
grid = collections.defaultdict(list)
for t in T:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1
    ty[t["s"]][t["type"]] += 1; ty[t["d"]][t["type"]] += 1
    grid[(int(t["x"] // 32), int(t["y"] // 32))].append(t)
def has_tr(x, y):
    for i in range(int(x // 32) - 1, int(x // 32) + 2):
        for j in range(int(y // 32) - 1, int(y // 32) + 2):
            for t in grid.get((i, j), []):
                if (t["x"] - x) ** 2 + (t["y"] - y) ** 2 <= near * near: return True
    return False
x0, y0, x1, y1 = box
Ds = np.asarray(D[y0:y1, x0:x1]); Ms = np.asarray(M[y0:y1, x0:x1])
hits = []
for axis in (0, 1):     # 0: scan rows (horizontal strips), 1: scan columns (vertical strips)
    A = Ds if axis == 0 else Ds.T
    B = Ms if axis == 0 else Ms.T
    for i in range(A.shape[0]):
        row = A[i]; m = row >= 0
        if not m.any(): continue
        dm = np.diff(m.astype(np.int8))
        ends = np.nonzero(dm == -1)[0]; starts = np.nonzero(dm == 1)[0] + 1
        if not len(ends) or not len(starts): continue
        k = np.searchsorted(starts, ends + 1); ok = k < len(starts)
        e = ends[ok]; s = starts[k[ok]]; gap = s - e - 1
        for ee, ss, gg in zip(e, s, gap):
            if gg < mingap or gg > maxgap: continue
            na, nb = int(row[ee]), int(row[ss])
            if na == nb: continue
            if ee - minrun + 1 < 0 or ss + minrun > len(row): continue
            if not (row[ee - minrun + 1:ee + 1] == na).all() or not (row[ss:ss + minrun] == nb).all(): continue
            mg = B[i, ee + 1:ss]
            if (mg >= 0).mean() < float(opt.get("mcov", 0.6)): continue
            vals, cnt = np.unique(mg[mg >= 0], return_counts=True)
            gate = int(vals[np.argmax(cnt)])
            hits.append((axis, i, int(ee), int(ss), na, nb, gate))
# group adjacent lines
hits.sort(key=lambda h: (h[0], h[4], h[5], h[6], h[2], h[1]))
groups = []
for h in hits:
    if groups:
        q = groups[-1]
        if q[0] == h[0] and tuple(q[4:7]) == tuple(h[4:7]) and h[1] == q[2] + 1 and abs(h[2] - q[3]) <= 3:
            q[2] = h[1]; q[7].append(h); continue
    groups.append([h[0], h[1], h[1], h[2], h[4], h[5], h[6], [h]])
res = []
for axis, l0, l1, e0, na, nb, gate, hs in groups:
    w = l1 - l0 + 1
    if w < 3: continue
    e = int(np.median([h[2] for h in hs])); s = int(np.median([h[3] for h in hs]))
    if axis == 0: cx, cy = x0 + (e + s) / 2, y0 + (l0 + l1) / 2
    else: cx, cy = x0 + (l0 + l1) / 2, y0 + (e + s) / 2
    if has_tr(cx, cy): continue
    tya = ty[na] + ty[nb]
    guess = "p" if tya["p"] > tya["n"] else ("n" if tya["n"] > tya["p"] else "?")
    res.append(dict(x=round(cx, 1), y=round(cy, 1), orient="h" if axis == 0 else "v", w=w, gap=s - e - 1,
                    a=na, b=nb, g=gate, type=guess))
def lab(n): return f"{n}{'(' + names[n] + ')' if n in names else ''}[g{g[n]} sd{sd[n]}]"
res.sort(key=lambda r: (r["y"], r["x"]))
json.dump(res, open(opt.get("out", "mtscan.json"), "w"))
print(len(res), "candidate missing transistors")
for r in res[:int(opt.get("show", 60))]:
    print(f"{r['type']} {r['orient']} ({r['x']},{r['y']}) w{r['w']} gap{r['gap']}: g={lab(r['g'])} {lab(r['a'])} | {lab(r['b'])}")
