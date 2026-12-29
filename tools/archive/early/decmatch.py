"""decmatch.py <snap.npz> <netlist> [key=p] [minn=3] [pure=0.99] [ph=1,2,3,4,5,6] [box=x0,y0,x1,y1]
For every SM5A instruction class (groups of opcodes with one meaning: LAX = 20-2F, RM = 04-07, ...; single opcodes
for the rest) find the nets whose value, as a function of the key byte, is 1 exactly on that class (or 0 exactly on
it).  A clean decoder has such a line for most classes; classes with no line point at missing or broken decode."""
import sys, os, json, collections
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
from sm5a_emu import MNEM
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
z = np.load(a[0]); snaps, nets, ph = z["snaps"], z["nets"], z["snapph"]
keys = [str(k) for k in z["reckeys"]]; R = {k: z["rec"][:, i] for i, k in enumerate(keys)}
byte = R["byte"].astype(np.int64)
sh = {"b": 0, "p": 1, "q": 2}[opt.get("key", "p")]
kb = np.roll(byte, sh); kb[:sh] = -1
minn = int(opt.get("minn", 3)); pure = float(opt.get("pure", 0.99))
cnt = collections.Counter(kb.tolist())
cyc = np.array([i for i, k in enumerate(kb) if k >= 0 and cnt[k] >= minn])
cyc = cyc[np.argsort(kb[cyc], kind="stable")]
gb, starts = np.unique(kb[cyc], return_index=True)
gsize = np.diff(np.append(starts, len(cyc)))


def cls(b):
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


gname = np.array([cls(int(b)) for b in gb])
classes = sorted(set(gname), key=lambda c: min(int(b) for b, g in zip(gb, gname) if g == c))
nl = json.load(open(a[1]))
pos = collections.defaultdict(list)
for t in nl["transistors"]:
    for k in ("g", "s", "d"): pos[t[k]].append((t["x"], t["y"]))
box = [float(v) for v in opt["box"].split(",")] if "box" in opt else None
phs = [int(v) for v in opt.get("ph", "1,2,3,4,5,6").split(",")]
found = collections.defaultdict(list)
for jj, j in enumerate(ph):
    if int(j) + 1 not in phs: continue
    s = snaps[cyc, jj, :]
    one = np.add.reduceat((s == 1).astype(np.int16), starts, axis=0)
    zero = np.add.reduceat((s == 0).astype(np.int16), starts, axis=0)
    maj = np.maximum(one, zero)
    purity = maj.sum(0) / len(cyc)
    v1 = one > zero
    good = (purity >= pure) & v1.any(0) & (~v1).any(0)
    for c in classes:
        m = gname == c
        hit1 = good & (v1 == m[:, None]).all(0)
        hit0 = good & (v1 == ~m[:, None]).all(0)
        for i in np.nonzero(hit1 | hit0)[0]:
            n = int(nets[i])
            if box and not any(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in pos[n]): continue
            found[c].append((n, int(j) + 1, 1 if hit1[i] else 0))
print(f"{len(gb)} key bytes in {len(classes)} classes; sub-phases {phs}")
hit = 0
for c in classes:
    nb = int((gname == c).sum())
    f = found.get(c, [])
    byn = collections.defaultdict(list)
    for n, j, v in f: byn[(n, v)].append(j)
    hit += bool(f)
    desc = "  ".join(f"{n}{'' if v else '(low)'}[{''.join(map(str, js))}]@{int(np.median([p[0] for p in pos[n]]))},{int(np.median([p[1] for p in pos[n]]))}"
                     for (n, v), js in list(byn.items())[:4])
    print(f"{c:6s} ({nb:2d} bytes): {len(byn):2d} nets  {desc}")
print(f"classes with a line: {hit} of {len(classes)}")
