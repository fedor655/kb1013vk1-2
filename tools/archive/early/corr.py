"""corr.py <snap.npz> <netlist> [min=0.97] [sig=...] [top=40] [box=x0,y0,x1,y1]
Correlation of the snapshotted net values (cosim.py snap=) with behavioural signals.

Signals (per machine cycle i): byte bits of the ROM byte fetched in cycle i (b0..b7), of cycle i-1 (p0..p7) and of
cycle i-2 (q0..q7); address bits (a0..a10); record fields acc0..3, bl0..3, bm0..2, c, skip.
For every net and snapshot sub-phase the agreement with every signal and with its complement is the fraction of
cycles with equal value (X counts as a miss).  Nets with agreement >= min are listed per signal.
Also: a census of the nets (constant 0 / 1 / X, toggling) per sub-phase."""
import sys, json, collections
import numpy as np

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
z = np.load(a[0])
snaps, nets, ph = z["snaps"], z["nets"], z["snapph"]
keys = [str(k) for k in z["reckeys"]]; rec = z["rec"]
R = {k: rec[:, i] for i, k in enumerate(keys)}
nl = json.load(open(a[1]))
xy = collections.defaultdict(list)
for t in nl["transistors"]:
    for k in ("g", "s", "d"): xy[t[k]].append((t["x"], t["y"]))
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
N, P, M = snaps.shape
print(f"cycles {N}, sub-phases {list(ph)}, nets {M}")
# census
for j in range(P):
    s = snaps[:, j, :]
    c0 = (s == 0).all(0); c1 = (s == 1).all(0); isx = ~np.isin(s, (0, 1))
    cx = isx.all(0); some = isx.any(0) & ~cx
    tog = ~(c0 | c1 | cx)
    print(f"  sub-phase {ph[j]}: const0 {c0.sum()}, const1 {c1.sum()}, always X {cx.sum()}, sometimes X {some.sum()}, varying {tog.sum()}")
sig = {}
byte = R["byte"]
prev = np.roll(byte, 1); prev[0] = 0
prev2 = np.roll(byte, 2); prev2[:2] = 0
for k in range(8):
    sig[f"b{k}"] = (byte >> k) & 1
    sig[f"p{k}"] = (prev >> k) & 1
    sig[f"q{k}"] = (prev2 >> k) & 1
for k in range(11): sig[f"a{k}"] = (R["addr"] >> k) & 1
for k in range(4):
    sig[f"acc{k}"] = (R["acc"] >> k) & 1; sig[f"bl{k}"] = (R["bl"] >> k) & 1
for k in range(3): sig[f"bm{k}"] = (R["bm"] >> k) & 1
sig["c"] = R["c"]; sig["skip"] = R["skip"]
if "sig" in opt: sig = {k: v for k, v in sig.items() if k in opt["sig"].split(",")}
mn = float(opt.get("min", 0.97)); top = int(opt.get("top", 40))
box = [float(v) for v in opt["box"].split(",")] if "box" in opt else None
def inbox(n):
    if box is None: return True
    return any(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in xy.get(int(n), []))
valid = [np.isin(snaps[:, j, :], (0, 1)) for j in range(P)]
for name, v in sig.items():
    if v.min() == v.max(): print(f"{name}: constant {v[0]}"); continue
    hits = []
    for j in range(P):
        s = snaps[:, j, :].astype(np.int16)
        eq = ((s == v[:, None]) & valid[j]).mean(0)
        ne = ((s == 1 - v[:, None]) & valid[j]).mean(0)
        for i in np.nonzero(eq >= mn)[0]: hits.append((eq[i], int(ph[j]), int(nets[i]), "+"))
        for i in np.nonzero(ne >= mn)[0]: hits.append((ne[i], int(ph[j]), int(nets[i]), "-"))
    hits = [h for h in hits if inbox(h[2])]
    hits.sort(key=lambda h: (-h[0], h[1]))
    byn = collections.defaultdict(list)
    for sc, j, n, pol in hits: byn[(n, pol)].append((j, sc))
    out = []
    for (n, pol), lst in sorted(byn.items(), key=lambda kv: -max(s for j, s in kv[1]))[:top]:
        p = xy.get(n, [(0, 0)]); x = int(np.median([q[0] for q in p])); y = int(np.median([q[1] for q in p]))
        out.append(f"{pol}{n}{'(' + names[n] + ')' if n in names else ''}@{x},{y}[{''.join(str(j) for j, s in sorted(lst))}]{max(s for j, s in lst):.3f}")
    print(f"{name} (ones {v.mean():.2f}): {len(byn)} nets: " + "  ".join(out))
