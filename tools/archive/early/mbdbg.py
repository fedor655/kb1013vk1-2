"""mbdbg.py work tile X Y [r] : mbridge.tile_bridges candidates within r px of (X,Y) with the rejection reason"""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import mbridge as mb
work, tid, X, Y = sys.argv[1], sys.argv[2], float(sys.argv[3]), float(sys.argv[4])
R = float(sys.argv[5]) if len(sys.argv) > 5 else 20
t = next(t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"] if t["id"] == tid)
d = os.path.join(work, "tiles", tid)
sub = np.load(os.path.join(d, "sub.npz"))["smreg"]
Lm = cv2.cvtColor(cv2.imread(os.path.join(d, "m.png")), cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32)
Ln = cv2.cvtColor(cv2.imread(os.path.join(d, "nm.png")), cv2.COLOR_BGR2LAB)[:, :, 0].astype(np.float32)
lx, ly = X - t["ox"], Y - t["oy"]
print("labels around:", np.unique(sub[int(ly) - 8:int(ly) + 9, int(lx) - 16:int(lx) + 17]))
for vertical in (True, False):
    lab = sub if vertical else sub.T
    cand = {}
    for x in range(lab.shape[1]):
        col = lab[:, x]
        s, e = mb._runs(col == 0)
        for a, b in zip(s, e):
            if a == 0 or b >= len(col): continue
            ka, kb = int(col[a - 1]), int(col[b])
            if ka == kb or ka == 0 or kb == 0: continue
            # position
            cx, cy = (x, (a + b) / 2) if vertical else ((a + b) / 2, x)
            if abs(cx - lx) > R or abs(cy - ly) > R: continue
            key = (min(ka, kb), max(ka, kb), a // 4)
            c = cand.setdefault(key, dict(xs=[], a=a, b=b, ka=ka, kb=kb))
            c["xs"].append(x); c["a"] = min(c["a"], a); c["b"] = max(c["b"], b)
    for key, c in cand.items():
        xs = np.array(sorted(c["xs"]))
        print(("V" if vertical else "H"), key, "gap", c["a"], c["b"], "len", c["b"] - c["a"], "cross", xs.min(), xs.max(), len(xs))

print("--- checks (as in tile_bridges)")
for vertical in (True, False):
    lab = sub if vertical else sub.T
    Lm_, Ln_ = (Lm, Ln) if vertical else (Lm.T, Ln.T)
    cand = {}
    for x in range(lab.shape[1]):
        col = lab[:, x]
        s, e = mb._runs(col == 0)
        for a, b in zip(s, e):
            if a == 0 or b >= len(col) or b - a > mb.GMAX: continue
            ka, kb = int(col[a - 1]), int(col[b])
            if ka == kb or ka == 0 or kb == 0: continue
            cx, cy = (x, (a + b) / 2) if vertical else ((a + b) / 2, x)
            if abs(cx - lx) > R or abs(cy - ly) > R: continue
            key = (min(ka, kb), max(ka, kb), a // 4)
            c = cand.setdefault(key, dict(xs=[], a=a, b=b, ka=ka, kb=kb, runs=[]))
            c["xs"].append(x); c["a"] = min(c["a"], a); c["b"] = max(c["b"], b); c["runs"].append((x, a, b))
    for key, c in cand.items():
        xs = np.array(sorted(c["xs"]))
        brk = np.nonzero(np.diff(xs) > 1)[0]
        g = max(np.split(xs, brk + 1), key=len)
        x0, x1 = int(g[0]), int(g[-1]) + 1
        a, b = c["a"], c["b"]
        ra = mb._width_at(lab, c["ka"], a - 1, x0, x1, True)
        rb = mb._width_at(lab, c["kb"], b, x0, x1, True)
        msg = f"{'V' if vertical else 'H'} {key} env {a}-{b} cross {x0}-{x1} runs {c['runs'][:12]} ra {ra} rb {rb}"
        if ra and rb:
            lo = (ra[0] + rb[0]) // 2; hi = (ra[1] + rb[1]) // 2
            rows = np.arange(a, b)
            cen = slice(lo + 2, hi - 2) if hi - lo > 6 else slice(lo + 1, hi - 1)
            el = slice(max(0, lo - 2), lo + 1); er = slice(hi - 1, hi + 2)
            rm = np.array([Lm_[y, cen].mean() - max(Lm_[y, el].mean(), Lm_[y, er].mean()) for y in rows])
            rn = np.array([Ln_[y, cen].mean() - max(Ln_[y, el].mean(), Ln_[y, er].mean()) for y in rows])
            msg += f" lo {lo} hi {hi} frac {float((rm >= mb.RIDGE).mean()):.2f} nmr {float(np.median(rn)):.1f}"
        print(msg)
