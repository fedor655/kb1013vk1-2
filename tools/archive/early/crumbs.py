"""crumbs.py <work> [maxa=60] [gap=3] : dangling transistor terminals (net with this one S/D only, no gate) that sit on a
small diffusion piece with a bigger piece just beyond it (along the source/drain axis, away from the gate centre)."""
import sys, os, json, pickle, collections
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
from egraph import components
work = sys.argv[1]; opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
maxa = int(opt.get("maxa", 60)); gap = int(opt.get("gap", 3))
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
key = D["key"]; comp = components(D)
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
cnt = collections.Counter(); gcnt = collections.Counter()
for t in D["TR"]:
    for k in (5, 6):
        if t[k] >= 0: cnt[int(comp[t[k]])] += 1
    if t[4] >= 0: gcnt[int(comp[t[4]])] += 1
cache = {}
def sub(tid):
    if tid not in cache:
        if len(cache) > 6: cache.clear()
        z = np.load(os.path.join(work, "tiles", tid, "sub.npz")); l = np.load(os.path.join(work, "tiles", tid, "labels.npz"))
        o = z["oreg"]; dn = l["dnet"]; ds = np.where(o > 0, dn[np.clip(o, 0, len(dn) - 1)], -1)
        cache[tid] = (z["sreg"], ds)
    return cache[tid]
out = []
for ti, t in enumerate(D["TR"]):
    for k in (5, 6):
        n = t[k]
        if n < 0: continue
        c = int(comp[n])
        if cnt[c] != 1 or gcnt[c] != 0: continue
        kk = key[n]
        if not (isinstance(kk, tuple) and len(kk) == 3 and kk[1] == "D"): continue
        tid, _, v = kk; tl = tiles[tid]; s, ds = sub(tid)
        ys, xs = np.nonzero(s == v)
        if not len(xs) or len(xs) > maxa: continue
        gx, gy = t[0] - tl["ox"], t[1] - tl["oy"]
        cx, cy = xs.mean(), ys.mean()
        dx, dy = cx - gx, cy - gy                       # from the gate centre to the crumb
        if abs(dx) >= abs(dy): ux, uy = (1 if dx > 0 else -1), 0
        else: ux, uy = 0, (1 if dy > 0 else -1)
        best = None
        for step in range(1, gap + 1):                  # pieces just beyond the crumb's far edge
            if ux: xe = (xs.max() if ux > 0 else xs.min()) + ux * step; pts = [(xe, y) for y in range(ys.min(), ys.max() + 1)]
            else: ye = (ys.max() if uy > 0 else ys.min()) + uy * step; pts = [(x, ye) for x in range(xs.min(), xs.max() + 1)]
            vals = [int(s[y, x]) for x, y in pts if 0 <= y < s.shape[0] and 0 <= x < s.shape[1]]
            vals = [q for q in vals if q > 0 and q != v and ds[q] >= 0]
            if vals:
                w = collections.Counter(vals).most_common(1)[0][0]
                best = (w, step); break
        if best is None: continue
        w, step = best
        na = int((s == w).sum())
        wn = D["key"].index((tid, "D", w)) if (tid, "D", w) in set(D["key"][max(0, n - 1):n + 1]) else None
        out.append((t[0], t[1], t[2], "sd"[k - 5], tid, v, len(xs), w, na, step))
print(len(out), f"dangling terminals on crumbs (<= {maxa} px) with a piece {gap} px or less beyond")
big = [o for o in out if o[8] >= 3 * o[6]]
print(len(big), "of them with the piece beyond >= 3x bigger")
for o in sorted(big)[:60]:
    print(f"  {o[2]} ({o[0]},{o[1]}) {o[3]}: crumb {o[4]}:{o[5]} {o[6]} px -> piece {o[7]} {o[8]} px at {o[9]} px")
