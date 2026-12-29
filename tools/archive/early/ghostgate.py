"""ghostgate.py <work> [out.json] [gallery.png] : every 'ghost' edge of the egraph (diffusion continuing under a
metal line, no transistor) checked on the no-metal photo. A real gate under the line shows as a darker band with
higher a* (dL < 0, da > 0) compared with the diffusion of the two joined pieces next to it; a ghost keeps L and
a*. For each ghost edge: Lab at the edge (median 3x3 of the darkest spot within 3 px along the strip) and the
reference (median over the two pieces' pixels 5..14 px away). Prints the distribution and the gate-like list."""
import sys, os, json
from collections import defaultdict
import numpy as np, cv2
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]
outp = sys.argv[2] if len(sys.argv) > 2 else None
gal = sys.argv[3] if len(sys.argv) > 3 else None
D = egraph.load(work); KINDS = egraph.KINDS; key = D["key"]
E = D["E"][~D["removed"]]
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
gk = KINDS.index("ghost")
subs = {}
def sub(tid):
    if tid not in subs: subs[tid] = np.load(os.path.join(work, "tiles", tid, "sub.npz"))["sreg"]
    return subs[tid]
rows = []
for u, v, kd, x, y in E:
    if int(kd) != gk: continue
    u, v = int(u), int(v); ku, kv = key[u], key[v]
    if not (isinstance(ku, tuple) and isinstance(kv, tuple) and ku[1] == "D" and kv[1] == "D"): continue
    X, Y = int(round(x)), int(round(y)); R = 16
    a = np.ascontiguousarray(nm[Y - R:Y + R + 1, X - R:X + R + 1])
    if a.shape[:2] != (2 * R + 1, 2 * R + 1): continue
    lab = cv2.cvtColor(a, cv2.COLOR_BGR2LAB).astype(np.float32)
    mask = np.zeros(a.shape[:2], bool)
    for k in (ku, kv):
        t = tiles[k[0]]; s = sub(k[0])
        y0, x0 = Y - R - t["oy"], X - R - t["ox"]
        if y0 < 0 or x0 < 0 or y0 + 2 * R + 1 > s.shape[0] or x0 + 2 * R + 1 > s.shape[1]: continue
        mask |= s[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1] == int(k[2])
    yy, xx = np.mgrid[-R:R + 1, -R:R + 1]; rr = np.hypot(yy, xx)
    cen = []
    for k in (ku, kv):
        t = tiles[k[0]]; s = sub(k[0])
        y0, x0 = Y - R - t["oy"], X - R - t["ox"]
        if y0 < 0 or x0 < 0 or y0 + 2 * R + 1 > s.shape[0] or x0 + 2 * R + 1 > s.shape[1]: cen.append(None); continue
        m = (s[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1] == int(k[2])) & (rr <= 12)
        cen.append((float(xx[m].mean()), float(yy[m].mean())) if m.sum() >= 4 else None)
    if None in cen: continue
    (ux, uy), (vx, vy) = cen
    ln = float(np.hypot(vx - ux, vy - uy))
    if ln < 4: continue
    ex, ey = (vx - ux) / ln, (vy - uy) / ln; px_, py_ = -ey, ex
    n = int(ln) + 1
    prof = []
    for i in range(n + 1):
        cx, cy = ux + ex * ln * i / n, uy + ey * ln * i / n
        vals = []
        for o in (-1, 0, 1):
            sx, sy = cx + px_ * o + R, cy + py_ * o + R
            ix, iy = int(round(sx)), int(round(sy))
            if 0 <= ix <= 2 * R and 0 <= iy <= 2 * R: vals.append(lab[iy, ix])
        prof.append(np.mean(vals, axis=0))
    prof = np.array(prof)
    if len(prof) < 6: continue
    endv = np.concatenate([prof[:2], prof[-2:]]).mean(axis=0)
    mid = prof[2:-2]; im = int(np.argmin(mid[:, 0]))
    best, rf = mid[im], endv
    d = best - rf
    rows.append(dict(x=X, y=Y, u=list(ku), v=list(kv), dL=float(d[0]), da=float(d[1]), db=float(d[2]),
                     L=float(best[0]), Lref=float(rf[0]), aref=float(rf[1]), bref=float(rf[2])))
dL = np.array([r["dL"] for r in rows]); da = np.array([r["da"] for r in rows])
print("ghost edges checked:", len(rows))
print("dL hist", np.histogram(dL, bins=[-100, -30, -20, -15, -10, -5, 0, 5, 100])[0].tolist())
print("da hist", np.histogram(da, bins=[-100, -5, 0, 5, 10, 15, 20, 30, 100])[0].tolist())
gate = [r for r in rows if r["dL"] < -10 and r["da"] > 8]
print("gate-like (dL < -10, da > 8):", len(gate))
for r in sorted(gate, key=lambda r: r["dL"])[:80]:
    print(f"  ({r['x']},{r['y']}) dL {r['dL']:.0f} da {r['da']:.0f} db {r['db']:.0f} Lref {r['Lref']:.0f} bref {r['bref']:.0f} {r['u']} {r['v']}")
if outp: json.dump(rows, open(outp, "w"))
if gal and gate:
    tl = []
    for r in sorted(gate, key=lambda r: r["dL"])[:64]:
        X, Y = r["x"], r["y"]
        a = np.ascontiguousarray(nm[Y - 20:Y + 21, X - 20:X + 21]).copy()
        a = cv2.resize(a, None, fx=4, fy=4, interpolation=cv2.INTER_CUBIC)
        cv2.circle(a, (82, 82), 14, (0, 0, 255), 1)
        cv2.putText(a, f"{X},{Y}", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
        cv2.putText(a, f"dL{r['dL']:.0f} da{r['da']:.0f}", (2, 160), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
        tl.append(a)
    while len(tl) % 8: tl.append(np.zeros_like(tl[0]))
    cv2.imwrite(gal, np.vstack([np.hstack(tl[i:i + 8]) for i in range(0, len(tl), 8)]))
    print("gallery", gal)
