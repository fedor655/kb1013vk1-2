"""barscan.py <work> [minpx=100] [share=0.75] [reach=6] [out=bars.json]
Diffusion components that are in no net (no terminal, no metal link) and lie >= share under the metal of a supply
rail (a net named VDD / VSS): missed contact bars.  For each: bbox, size, rail, and the nets of the diffusion pieces
within `reach` px of it (>= 4 px of border) with their terminal counts - the pieces a bar contact would feed."""
import sys, os, json, collections
import numpy as np, cv2
work = sys.argv[1]
opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
minpx = int(opt.get("minpx", 100)); share = float(opt.get("share", 0.75)); reach = int(opt.get("reach", 6))
C = np.load(os.path.join(work, "gcompD.npy"), mmap_mode="r")
G = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r")
nl = json.load(open(os.path.join(work, "chip_netlist.json")))
names = {int(k): v.get("name") or "" for k, v in nl["nets"].items()}
cnt = collections.Counter()
for t in nl["transistors"]:
    cnt[(t["g"], "g")] += 1; cnt[(t["s"], "sd")] += 1; cnt[(t["d"], "sd")] += 1
rails = np.array(sorted(n for n, s in names.items() if s in ("VDD", "VSS")))
H, W = C.shape
tot = collections.Counter(); under = collections.defaultdict(collections.Counter)
bb = {}
B = 512
for y0 in range(0, H, B):
    c = np.asarray(C[y0:y0 + B]); g = np.asarray(G[y0:y0 + B]); m = np.asarray(M[y0:y0 + B])
    v = c[c >= 0]
    tot.update(dict(zip(*np.unique(v, return_counts=True))))
    sel = (c >= 0) & (g < 0) & np.isin(m, rails)
    ys, xs = np.nonzero(sel)
    if not len(ys): continue
    cc = c[ys, xs]; mm = m[ys, xs]
    for (ci, mi), k in collections.Counter(zip(cc.tolist(), mm.tolist())).items(): under[ci][mi] += k
    for ci in np.unique(cc):
        w = cc == ci; X0, X1, Y0, Y1 = xs[w].min(), xs[w].max(), ys[w].min() + y0, ys[w].max() + y0
        if ci in bb:
            a = bb[ci]; bb[ci] = (min(a[0], X0), min(a[1], Y0), max(a[2], X1), max(a[3], Y1))
        else: bb[ci] = (X0, Y0, X1, Y1)
out = []
K = np.ones((2 * reach + 1, 2 * reach + 1), np.uint8)
for ci, u in under.items():
    n = tot[ci]; rail, k = u.most_common(1)[0]
    if n < minpx or k < share * n: continue
    x0, y0, x1, y1 = bb[ci]
    X0, Y0, X1, Y1 = max(0, x0 - reach - 30), max(0, y0 - reach - 30), min(W, x1 + reach + 31), min(H, y1 + reach + 31)
    c = np.asarray(C[Y0:Y1, X0:X1]); g = np.asarray(G[Y0:Y1, X0:X1])
    mk = (c == ci).astype(np.uint8)
    ring = cv2.dilate(mk, K).astype(bool) & ~mk.astype(bool)
    nb = collections.Counter(int(q) for q in g[ring] if q >= 0)
    nbs = [(q, kk, names.get(q, ""), cnt[(q, "g")], cnt[(q, "sd")]) for q, kk in nb.most_common() if kk >= 4]
    out.append(dict(comp=int(ci), px=int(n), rail=int(rail), railname=names.get(int(rail), ""), share=round(k / n, 2),
                    bbox=[int(x0), int(y0), int(x1), int(y1)], nb=nbs))
out.sort(key=lambda r: -sum(1 for q in r["nb"] if q[2] not in ("VDD", "VSS")))
nfeed = 0
for r in out:
    feed = [q for q in r["nb"] if q[2] not in ("VDD", "VSS")]
    nfeed += len(feed)
    if feed:
        print(f"comp {r['comp']} {r['px']} px bbox {r['bbox']} under {r['rail']}({r['railname']}) {r['share']}: "
              f"{len(feed)} nets: " + " ".join(f"{q}[{kk}px g{gg} sd{sd}]" for q, kk, _, gg, sd in feed[:10]))
print(f"{len(out)} unlinked diffusion components under rails (>= {minpx} px, >= {share}); "
      f"{sum(1 for r in out if any(q[2] not in ('VDD', 'VSS') for q in r['nb']))} touch non-rail nets, {nfeed} such nets")
if "out" in opt: json.dump(out, open(opt["out"], "w"), default=int)
