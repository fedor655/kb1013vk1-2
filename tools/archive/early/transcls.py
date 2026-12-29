"""transcls.py <snap.npz> <netlist> [sp=1] [lag=2] [minT=20] [top=60] [box=x0,y0,x1,y1]
Which instructions make a net change?  For snapshot sub-phase sp, a transition of net n between cycle c-1 and c is
charged to the instruction byte[c - lag] (lag 2: the byte fetched two cycles before c executes during cycle c-1).
Per net: number of transitions T and the instruction classes (opfunc grp names) charged, with the share of T of the
top 3 classes ('purity').  Nets with T >= minT are ranked by purity (then T); register bits should change only under
their writing instructions.  Also the per-class baseline (share of all cycles) is shown for reference."""
import sys, os, json, collections
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.append(os.path.join(P, "tools"))
from sm5a_emu import MNEM
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
z = np.load(a[0])
snaps, nets, ph = z["snaps"], z["nets"], z["snapph"]
keys = [str(k) for k in z["reckeys"]]; rec = z["rec"]
R = {k: rec[:, i] for i, k in enumerate(keys)}
byte = R["byte"].astype(np.int64)
sp = int(opt.get("sp", 1)); lag = int(opt.get("lag", 2)); minT = int(opt.get("minT", 20))
jj = list(ph).index(sp - 1)


def grp(b):
    hi, q = b & 0xf0, b & 0xfc
    if hi == 0x20: return "LAX"
    if hi == 0x30: return "ADX"
    if hi == 0x40: return "LB"
    if hi == 0x70: return "SSR"
    if b >= 0xc0: return "TRS"
    if b >= 0x80: return "TR"
    nm = {0x04: "RM", 0x0c: "SM", 0x10: "EXC", 0x14: "EXCI", 0x18: "LDA", 0x1c: "EXCD", 0x54: "TM"}
    if q in nm: return nm[q]
    return MNEM.get(b, {0x5e: "5E", 0x5f: "LBL"}.get(b, f"?{b:02X}"))


cls = np.array([grp(int(b)) for b in byte])
base = collections.Counter(cls[lag:].tolist())
N = len(byte)
v = snaps[:, jj, :]
tr = v[1:] != v[:-1]                     # transitions between c-1 and c, c = 1..N-1
c_idx = np.arange(1, N)
ok = c_idx - lag >= 0
tr = tr[ok]; src = cls[c_idx[ok] - lag]
nl = json.load(open(a[1]))
xy = collections.defaultdict(list)
for t in nl["transistors"]:
    for k in ("g", "s", "d"): xy[t[k]].append((t["x"], t["y"]))
box = [float(q) for q in opt["box"].split(",")] if "box" in opt else None
T = tr.sum(0)
res = []
for i in np.nonzero(T >= minT)[0]:
    n = int(nets[i])
    p = xy.get(n, [])
    if not p: continue
    mx, my = float(np.median([q[0] for q in p])), float(np.median([q[1] for q in p]))
    if box and not (box[0] <= mx <= box[2] and box[1] <= my <= box[3]): continue
    if "skip" in opt:
        sx0, sy0, sx1, sy1 = map(float, opt["skip"].split(","))
        if sx0 <= mx <= sx1 and sy0 <= my <= sy1: continue
    c = collections.Counter(src[tr[:, i]].tolist())
    tot = sum(base.values())
    W = {k: o for k, o in c.items() if o >= 3 and o / (T[i] * base[k] / tot) >= float(opt.get("enr", 3))}
    cov = sum(W.values()) / T[i]
    res.append((cov, int(T[i]), n, mx, my, sorted(W.items(), key=lambda kv: -kv[1])[:8]))
res.sort(key=lambda r: (-r[0], -r[1]))
print(f"cycles {N}, sub-phase {sp}, lag {lag}; {len(res)} nets with >= {minT} transitions")
print("baseline:", " ".join(f"{k}:{v / sum(base.values()):.3f}" for k, v in base.most_common(14)))
for pur, Tn, n, mx, my, mc in res[:int(opt.get("top", 60))]:
    print(f"{n:6d} @{mx:.0f},{my:.0f} T{Tn:4d} cov {pur:.2f}: " + " ".join(f"{k}:{v}" for k, v in mc))
