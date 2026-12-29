"""xgap.py <work> <netlist> [mingap=3] [maxgap=24] [minw=4] [maxw=30] [minlen=6] [bright=0.5] [out=xgap.json] [show=80]
Metal wires interrupted where they cross something (a diffusion line, a step): along every column (vertical wires) and
every row (horizontal wires) a metal run of net a, a gap of mingap..maxgap px with no metal, then a run of net b != a,
both runs >= minlen px long.  Columns (rows) with the same (a, b) and gap position are grouped; groups minw..maxw wide
are kept.  For each group: the share of gap pixels lying on diffusion (gnetD), and 'bright' = the share of gap pixels
whose luminance on the metal photo (gm.npy) is above the midpoint between the wire's own luminance (the 4 px at both
ends of the gap) and the field beside the wire (2..6 px left / right of the group).  Sorted: undriven side first."""
import sys, os, json, collections
import numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[2:] if "=" in x)
work = a[0]; nl = json.load(open(a[1]))
mingap, maxgap = int(opt.get("mingap", 3)), int(opt.get("maxgap", 24))
minw, maxw, minlen = int(opt.get("minw", 4)), int(opt.get("maxw", 30)), int(opt.get("minlen", 6))
M = np.load(os.path.join(work, "gnetM.npy"), mmap_mode="r"); D = np.load(os.path.join(work, "gnetD.npy"), mmap_mode="r")
G = np.load(os.path.join(work, "gm.npy"), mmap_mode="r")
H, W = M.shape
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
g, sd = collections.Counter(), collections.Counter()
for t in nl["transistors"]:
    g[t["g"]] += 1; sd[t["s"]] += 1; sd[t["d"]] += 1


def scan(axis):
    """axis 0: vertical wires (scan columns); returns list of (a, b, line_index, e, s)"""
    L = W if axis == 0 else H
    out = []
    CH = 256
    for c0 in range(0, L, CH):
        c1 = min(L, c0 + CH)
        A = np.asarray(M[:, c0:c1]) if axis == 0 else np.asarray(M[c0:c1, :]).T
        met = A >= 0
        n = A.shape[0]
        for j in range(A.shape[1]):
            col = A[:, j]; m = met[:, j]
            if not m.any(): continue
            dm = np.diff(m.astype(np.int8))
            ends = np.nonzero(dm == -1)[0]          # m[e] True, m[e+1] False
            starts = np.nonzero(dm == 1)[0] + 1     # m[s] True, m[s-1] False
            if not len(ends) or not len(starts): continue
            k = np.searchsorted(starts, ends + 1)
            ok = k < len(starts)
            e = ends[ok]; s = starts[k[ok]]
            gap = s - e - 1
            sel = (gap >= mingap) & (gap <= maxgap)
            for ee, ss in zip(e[sel], s[sel]):
                na, nb = int(col[ee]), int(col[ss])
                if na == nb: continue
                if ee - minlen + 1 < 0 or ss + minlen > n: continue
                if not (col[ee - minlen + 1:ee + 1] == na).all() or not (col[ss:ss + minlen] == nb).all(): continue
                out.append((na, nb, c0 + j, int(ee), int(ss)))
    return out


res = []
for axis in (0, 1):
    hits = scan(axis)
    hits.sort(key=lambda h: (h[0], h[1], h[3], h[2]))
    groups = []
    for h in hits:
        if groups:
            gq = groups[-1]
            if gq[0] == h[0] and gq[1] == h[1] and h[2] == gq[3] + 1 and abs(h[3] - gq[4]) <= 3:
                gq[3] = h[2]; gq[5].append(h); continue
        groups.append([h[0], h[1], h[2], h[2], h[3], [h]])
    for na, nb, l0, l1, e0, hs in groups:
        w = l1 - l0 + 1
        if w < minw or w > maxw: continue
        e = min(h[3] for h in hs); s = max(h[4] for h in hs)
        # both pieces must END at the gap: at a's last row / b's first row the piece may not run on sideways beyond
        # the group (that is two parallel lines, not a cut wire)
        eA = max(h[3] for h in hs); sB = min(h[4] for h in hs)
        lo_, hi_ = max(0, l0 - 40), l1 + 41
        DEP = int(opt.get("depth", 7))
        if axis == 0:
            rowA = np.asarray(M[max(0, eA - DEP + 1):eA + 1, lo_:hi_]); rowB = np.asarray(M[sB:sB + DEP, lo_:hi_])
        else:
            rowA = np.asarray(M[lo_:hi_, max(0, eA - DEP + 1):eA + 1]).T; rowB = np.asarray(M[lo_:hi_, sB:sB + DEP]).T
        idx = np.arange(lo_, lo_ + rowA.shape[1])
        out_ = (idx < l0 - 4) | (idx > l1 + 4)
        if ((rowA == na) & out_[None, :]).sum() > 2 * DEP or ((rowB == nb) & out_[None, :]).sum() > 2 * DEP: continue
        # gap box in image coordinates
        if axis == 0: ys, xs = slice(e + 1, s), slice(l0, l1 + 1)
        else: ys, xs = slice(l0, l1 + 1), slice(e + 1, s)
        dgap = np.asarray(D[ys, xs]) >= 0
        lum = lambda arr: np.asarray(arr, dtype=np.float32).mean(-1)
        gl = lum(G[ys, xs])
        if axis == 0:
            wire = np.concatenate([lum(G[e - 3:e + 1, xs]).ravel(), lum(G[s:s + 4, xs]).ravel()])
            side = np.concatenate([lum(G[ys, max(0, l0 - 6):max(0, l0 - 2)]).ravel(), lum(G[ys, l1 + 3:l1 + 7]).ravel()])
        else:
            wire = np.concatenate([lum(G[ys, e - 3:e + 1]).ravel(), lum(G[ys, s:s + 4]).ravel()])
            side = np.concatenate([lum(G[max(0, l0 - 6):max(0, l0 - 2), xs]).ravel(), lum(G[l1 + 3:l1 + 7, xs]).ravel()])
        wl, fl = float(np.median(wire)), float(np.median(side)) if side.size else 0.0
        thr = (wl + fl) / 2
        br = float((gl > thr).mean()) if wl > fl + 10 else 0.0
        # contrast: per gap line (row for a vertical wire), the wire's mean luminance against the darker of the two
        # sides (2..7 px beside the wire); share of gap lines where the wire is brighter by >= 12
        if axis == 0:
            gw = lum(G[e + 1:s, l0:l1 + 1]).mean(1)
            sl = lum(G[e + 1:s, max(0, l0 - 7):max(0, l0 - 2)]).mean(1) if l0 >= 7 else gw * 0 + 255
            sr = lum(G[e + 1:s, l1 + 3:l1 + 8]).mean(1)
        else:
            gw = lum(G[l0:l1 + 1, e + 1:s]).mean(0)
            sl = lum(G[max(0, l0 - 7):max(0, l0 - 2), e + 1:s]).mean(0) if l0 >= 7 else gw * 0 + 255
            sr = lum(G[l1 + 3:l1 + 8, e + 1:s]).mean(0)
        con = float((gw > np.minimum(sl, sr) + 12).mean()) if len(gw) else 0.0
        cx = (l0 + l1) / 2 if axis == 0 else (e + s) / 2
        cy = (e + s) / 2 if axis == 0 else (l0 + l1) / 2
        res.append(dict(axis="v" if axis == 0 else "h", a=na, b=nb, x=round(cx, 1), y=round(cy, 1), w=w, gap=s - e - 1,
                        diff=round(float(dgap.mean()), 2), bright=round(br, 2), con=round(con, 2), wl=round(wl), fl=round(fl)))
def drv(n): return sd[n] > 0 or n in names
def lab(n): return f"{n}{'(' + names[n] + ')' if n in names else ''}[g{g[n]} sd{sd[n]}]"
res.sort(key=lambda r: -r["con"])
json.dump(res, open(opt.get("out", "xgap.json"), "w"))
br_min = float(opt.get("bright", 0.5))
sel = [r for r in res if r["con"] >= br_min]
print(f"{len(res)} groups, {len(sel)} with bright >= {br_min}; undriven side in {sum(not (drv(r['a']) and drv(r['b'])) for r in sel)}")
for r in sel[:int(opt.get("show", 80))]:
    print(f"{r['axis']} ({r['x']},{r['y']}) w{r['w']} gap{r['gap']} diff{r['diff']} bright{r['bright']} con{r['con']} ({r['wl']}/{r['fl']}): {lab(r['a'])} | {lab(r['b'])}")
