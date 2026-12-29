"""corrcls.py <snap.npz> <netlist> [lo=0x20] [hi=0x2f] [shift=1,2] [min=0.95] [top=12]
Event-conditioned correlation: cycles c whose byte[c - shift] lies in [lo, hi] (e.g. LAX 0x20..0x2F); for each net
and sub-phase the agreement of the net with bit k (k = 0..3) of that byte over those cycles only (X = miss).
Nets that are constant over the selected cycles are skipped.  Lists the best nets per bit and shift."""
import sys, json, collections
import numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
z = np.load(a[0])
snaps, nets, ph = z["snaps"], z["nets"], z["snapph"]
keys = [str(k) for k in z["reckeys"]]; rec = z["rec"]
R = {k: rec[:, i] for i, k in enumerate(keys)}
byte = R["byte"].astype(np.int64)
lo, hi = int(opt.get("lo", "0x20"), 0), int(opt.get("hi", "0x2f"), 0)
mn = float(opt.get("min", 0.95)); top = int(opt.get("top", 12))
nl = json.load(open(a[1])); T = nl["transistors"]
xy = collections.defaultdict(list)
for t in T:
    for k in ("g", "s", "d"): xy[t[k]].append((t["x"], t["y"]))
def where(n):
    p = xy.get(n, [])
    return f"@{int(np.median([q[0] for q in p]))},{int(np.median([q[1] for q in p]))}" if p else ""
for sh in map(int, opt.get("shift", "1,2").split(",")):
    cyc = np.array([c for c in range(sh, len(byte)) if lo <= byte[c - sh] <= hi])
    src = byte[cyc - sh]
    print(f"shift {sh}: {len(cyc)} cycles, distinct bytes {sorted(set((src & 0xff).tolist()))[:20]}")
    for k in range(int(opt.get("bits", 4))):
        bit = (src >> k) & 1
        best = []
        for jj in range(snaps.shape[1]):
            s = snaps[cyc, jj, :]
            var = (s.min(0) != s.max(0))
            agree = ((s == bit[:, None]).sum(0)) / len(cyc)
            for sign, ag in (("+", agree), ("-", ((s == (1 - bit)[:, None]).sum(0)) / len(cyc))):
                idx = np.nonzero(var & (ag >= mn))[0]
                for i in idx: best.append((float(ag[i]), sign, int(nets[i]), jj + 1))
        best.sort(reverse=True)
        seen = set(); out = []
        for ag, sign, n, j in best:
            if n in seen: continue
            seen.add(n); out.append(f"{sign}{n}{where(n)}[sp{j}]{ag:.3f}")
        print(f"  bit {k} (ones {bit.mean():.2f}): {len(seen)} nets: " + "  ".join(out[:top]))
