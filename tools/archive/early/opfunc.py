"""opfunc.py <snap.npz> <netlist> [key=p] [minn=3] [pure=0.99] [maxcubes=6] [box=x0,y0,x1,y1] [nets=list.json] [out=opfunc.json] [show=60]
Which nets are functions of the instruction byte?  The IR latches the byte of fetch i in sub-phase 6 of cycle i, so in
sub-phases 1..5 of cycle i+1 the decoder sees byte[i]: key p = the previous fetch's byte (b = this fetch's byte,
q = the one before p).  For every net and snapshot sub-phase the cycles are grouped by the key byte (groups with fewer
than minn cycles are ignored); purity = fraction of the remaining cycles whose value equals the majority value of their
group.  Nets that are pure (>= pure), 0/1 in every group and not constant are listed by function: the set of key bytes
giving 1, as a greedy cube cover (bits 7..0, '-' = don't care; bytes never seen are don't cares), with the SM5A
mnemonics of the 1-set (name n/m = n of the m seen bytes of that group give 1)."""
import sys, os, json, collections, itertools
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
from sm5a_emu import MNEM

a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
z = np.load(a[0])
snaps, nets, ph = z["snaps"], z["nets"], z["snapph"]
keys = [str(k) for k in z["reckeys"]]; rec = z["rec"]
R = {k: rec[:, i] for i, k in enumerate(keys)}
byte = R["byte"].astype(np.int64)
kn = opt.get("key", "p")
sh = {"b": 0, "p": 1, "q": 2}[kn]
kb = np.roll(byte, sh); kb[:sh] = -1
minn = int(opt.get("minn", 3)); pure = float(opt.get("pure", 0.99)); maxc = int(opt.get("maxcubes", 6))
cnt = collections.Counter(kb.tolist())
cyc = np.array([i for i, k in enumerate(kb) if k >= 0 and cnt[k] >= minn])
cyc = cyc[np.argsort(kb[cyc], kind="stable")]
gb, starts = np.unique(kb[cyc], return_index=True)
gsize = np.diff(np.append(starts, len(cyc)))
G = len(gb)
print(f"cycles {len(byte)}, used {len(cyc)} in {G} byte groups (key {kn}, min {minn} cycles); "
      f"{len(cnt)} distinct key bytes in all")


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


gname = [grp(int(b)) for b in gb]
gtot = collections.Counter(gname)

# all 3^8 cubes over the seen bytes
cm, cv = [], []
for t in itertools.product((0, 1, 2), repeat=8):
    m = v = 0
    for k, c in enumerate(t):
        if c != 2: m |= 1 << k; v |= c << k
    cm.append(m); cv.append(v)
cm = np.array(cm); cv = np.array(cv)
C = (gb[None, :] & cm[:, None]) == cv[:, None]
lits = np.array([bin(m).count("1") for m in cm])


def cstr(i):
    return "".join("-" if not (cm[i] >> k & 1) else str(cv[i] >> k & 1) for k in range(7, -1, -1))


def cover(o):
    zr = ~o
    ok = ~C[:, zr].any(1) & C[:, o].any(1)
    cand = np.nonzero(ok)[0]
    unc = o.copy(); out = []
    while unc.any() and len(out) < maxc and len(cand):
        gain = C[cand][:, unc].sum(1)
        best = cand[np.lexsort((lits[cand], -gain))[0]]
        if gain.max() == 0: break
        out.append(int(best)); unc &= ~C[best]
    return out, int(unc.sum())


nl = json.load(open(a[1]))
gpos = collections.defaultdict(list); spos = collections.defaultdict(list)
for t in nl["transistors"]:
    gpos[t["g"]].append((t["x"], t["y"]))
    for k in ("s", "d"): spos[t[k]].append((t["x"], t["y"]))
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
box = [float(v) for v in opt["box"].split(",")] if "box" in opt else None
only = set(json.load(open(opt["nets"]))) if "nets" in opt else None      # nets=FILE: a JSON list of net ids


def inbox(n):
    if only is not None: return n in only
    if box is None: return True
    return any(box[0] <= x <= box[2] and box[1] <= y <= box[3] for x, y in gpos.get(n, []) + spos.get(n, []))


def where(n):
    s = []
    for lab, d in (("g", gpos), ("sd", spos)):
        p = d.get(n, [])
        if p: s.append(f"{lab}{len(p)}@{int(np.median([q[0] for q in p]))},{int(np.median([q[1] for q in p]))}")
    return " ".join(s)


funcs = collections.defaultdict(list)          # signature -> [(net, sub-phase)]
for jj, j in enumerate(ph):
    s = snaps[cyc, jj, :]
    one = np.add.reduceat((s == 1).astype(np.int16), starts, axis=0)
    zero = np.add.reduceat((s == 0).astype(np.int16), starts, axis=0)
    xx = gsize[:, None] - one - zero
    maj = np.maximum(np.maximum(one, zero), xx)
    purity = maj.sum(0) / len(cyc)
    v1 = (one > zero) & (one >= xx); v0 = (zero >= one) & (zero >= xx)
    good = (v1 | v0).all(0) & (purity >= pure) & v1.any(0) & v0.any(0)
    idx = np.nonzero(good)[0]
    print(f"  sub-phase {j + 1}: {len(idx)} nets are non-constant functions of the key byte")
    for i in idx:
        n = int(nets[i])
        if inbox(n): funcs[np.packbits(v1[:, i]).tobytes()].append((n, int(j) + 1))

res = []
for sig, lst in funcs.items():
    o = np.unpackbits(np.frombuffer(sig, np.uint8))[:G].astype(bool)
    cubes, left = cover(o)
    ones = collections.Counter(gname[k] for k in np.nonzero(o)[0])
    mn = " ".join(f"{g}" + ("" if c == gtot[g] else f" {c}/{gtot[g]}") for g, c in sorted(ones.items(), key=lambda kv: -kv[1]))
    bynet = collections.defaultdict(list)
    for n, j in lst: bynet[n].append(j)
    res.append(dict(cubes=[cstr(c) for c in cubes], left=left, n1=int(o.sum()), mn=mn,
                    nets={n: sorted(js) for n, js in bynet.items()}, ones=[int(b) for b in gb[o]]))
res.sort(key=lambda r: (len(r["cubes"]) + 99 * (r["left"] > 0), -len(r["nets"])))
show = int(opt.get("show", 60))
print(f"{len(res)} distinct functions over {sum(len(r['nets']) for r in res)} nets; "
      f"{sum(len(r['cubes']) == 1 and not r['left'] for r in res)} are single cubes")
for r in res[:show]:
    nets_s = "  ".join(f"{n}{'(' + names[n] + ')' if n in names else ''}[{''.join(map(str, js))}] {where(n)}"
                       for n, js in list(r["nets"].items())[:4])
    more = f" (+{len(r['nets']) - 4} nets)" if len(r["nets"]) > 4 else ""
    print(f"{' + '.join(r['cubes'])}{' +' + str(r['left']) + ' left' if r['left'] else ''}  ones {r['n1']}/{G}: {r['mn']}")
    print(f"      {nets_s}{more}")
if "out" in opt:
    json.dump(dict(key=kn, bytes=[int(b) for b in gb], funcs=[{**r, "nets": {str(k): v for k, v in r["nets"].items()}}
                                                             for r in res]), open(opt["out"], "w"))
    print("->", opt["out"])
