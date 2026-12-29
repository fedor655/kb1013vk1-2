"""shadowdbg.py <work> x0 y0 x1 y1 : the shadow-link statistics (egraph.add_shadow_links) of the piece pairs whose gap
lies in the box: crossings, dark / pale / metal shares, the colours of both pieces."""
import sys, os, json
import numpy as np
P = r"D:/kb1013vk1-2"
sys.path.insert(0, os.path.join(P, "tools"))
import egraph
work = sys.argv[1]; bx0, by0, bx1, by1 = map(int, sys.argv[2:6])
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
for t in tiles:
    tid, ox, oy, c = t["id"], t["ox"], t["oy"], t["core"]
    if bx1 < c[0] or bx0 >= c[2] or by1 < c[1] or by0 >= c[3]: continue
    L_ = egraph.load_sub(work, tid); s = L_["sreg"]; ds = L_["dsub"]; sm = L_["smreg"]
    pc = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["pc"]
    ok = np.zeros(int(s.max()) + 1, bool); m_ = ds[:len(ok)] >= 0; ok[:len(m_)] = m_; ok[0] = False
    lab_ = np.where(ok[s], s, 0)
    acc = {}
    for horiz in (True, False):
        rng = range(by0 - oy, by1 - oy + 1) if horiz else range(bx0 - ox, bx1 - ox + 1)
        for q in rng:
            line = lab_[q] if horiz else lab_[:, q]
            xs = np.nonzero(line)[0]
            if len(xs) < 2: continue
            gap = xs[1:] - xs[:-1] - 1; a = line[xs[:-1]]; b = line[xs[1:]]
            for i in np.nonzero((gap >= 1) & (gap <= 6) & (a != b))[0]:
                g_ = np.arange(xs[i] + 1, xs[i + 1])
                gx, gy = (g_, np.full(len(g_), q)) if horiz else (np.full(len(g_), q), g_)
                if not ((bx0 <= gx.mean() + ox <= bx1) and (by0 <= gy.mean() + oy <= by1)): continue
                k = tuple(sorted((int(a[i]), int(b[i]))))
                r = acc.setdefault(k, [0, 0, 0, 0, 0, [], []])
                cl = pc[gy, gx]
                r[0] += 1; r[1] += len(cl); r[2] += int((cl == 0).sum()); r[3] += int(np.isin(cl, (1, 3, 5)).sum())
                r[4] += int((sm[gy, gx] > 0).sum()); r[5] += (gx + ox).tolist(); r[6] += (gy + oy).tolist()
    nl_ = int(s.max()) + 1
    nn = np.bincount(s[pc == 2], minlength=nl_); pp = np.bincount(s[pc == 4], minlength=nl_)
    for (a, b), (cr, npx, ndk, npl, nmt, gxs, gys) in acc.items():
        print(f"{tid} pieces {a},{b}: cross {cr} px {npx} dark {ndk / npx:.2f} pale {npl / npx:.2f} metal {nmt / npx:.2f} "
              f"n/p a {nn[a]}/{pp[a]} b {nn[b]}/{pp[b]} at ({np.median(gxs):.0f},{np.median(gys):.0f}) "
              f"box x {min(gxs)}-{max(gxs)} y {min(gys)}-{max(gys)}")
