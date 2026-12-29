"""ghostpale.py <work> [out.json] : every ghost edge (diffusion - diffusion under metal, no transistor) of the
egraph, profiled on the no-metal photo along the line between the two pieces' local centroids: the palest spot
in the middle vs the two ends (dL, da, db; OpenCV Lab). Wide p transistors' thin-oxide stripes are pale cyan
(dL +40..+60, da -10..-20); a true ghost keeps L. Prints the histogram per diffusion type (well -> n)."""
import sys, os, json
import numpy as np, cv2
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else None
D = egraph.load(work); key = D["key"]
E = D["E"][~D["removed"]]
tiles = {t["id"]: t for t in json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]}
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
gk = egraph.KINDS.index("ghost")
cache = {}
def tile_arrays(tid):
    if tid not in cache:
        if len(cache) > 6: cache.clear()
        s = np.load(os.path.join(work, "tiles", tid, "sub.npz"))["sreg"]
        w = np.load(os.path.join(work, "tiles", tid, "labels.npz"))["well"]
        cache[tid] = (s, w)
    return cache[tid]
rows = []
R = 16
yy, xx = np.mgrid[-R:R + 1, -R:R + 1]; rr = np.hypot(yy, xx)
for u, v, kd, x, y in E:
    if int(kd) != gk: continue
    ku, kv = key[int(u)], key[int(v)]
    if not (isinstance(ku, tuple) and isinstance(kv, tuple) and ku[1] == "D" and kv[1] == "D"): continue
    X, Y = int(round(x)), int(round(y))
    a = np.ascontiguousarray(nm[Y - R:Y + R + 1, X - R:X + R + 1])
    if a.shape[:2] != (2 * R + 1, 2 * R + 1): continue
    lab = cv2.cvtColor(a, cv2.COLOR_BGR2LAB).astype(np.float32)
    cen = []; well = None
    for k in (ku, kv):
        t = tiles[k[0]]; s, w = tile_arrays(k[0])
        y0, x0 = Y - R - t["oy"], X - R - t["ox"]
        if y0 < 0 or x0 < 0 or y0 + 2 * R + 1 > s.shape[0] or x0 + 2 * R + 1 > s.shape[1]: cen.append(None); continue
        m = (s[y0:y0 + 2 * R + 1, x0:x0 + 2 * R + 1] == int(k[2])) & (rr <= 12)
        cen.append((float(xx[m].mean()), float(yy[m].mean())) if m.sum() >= 4 else None)
        if well is None: well = bool(w[Y - t["oy"], X - t["ox"]])
    if None in cen: continue
    (ux, uy), (vx, vy) = cen
    ln = float(np.hypot(vx - ux, vy - uy))
    if ln < 4: continue
    ex, ey = (vx - ux) / ln, (vy - uy) / ln; px_, py_ = -ey, ex
    n = int(ln) + 1; prof = []
    for i in range(n + 1):
        cx, cy = ux + ex * ln * i / n, uy + ey * ln * i / n
        vals = [lab[int(round(cy + py_ * o + R)), int(round(cx + px_ * o + R))] for o in (-1, 0, 1)
                if 0 <= int(round(cx + px_ * o + R)) <= 2 * R and 0 <= int(round(cy + py_ * o + R)) <= 2 * R]
        prof.append(np.mean(vals, axis=0))
    prof = np.array(prof)
    if len(prof) < 6: continue
    endv = np.concatenate([prof[:2], prof[-2:]]).mean(axis=0)
    mid = prof[2:-2]; im = int(np.argmax(mid[:, 0])); d = mid[im] - endv
    rows.append(dict(x=X, y=Y, u=list(ku), v=list(kv), well=well, dL=float(d[0]), da=float(d[1]), db=float(d[2]),
                     L=float(mid[im][0]), Lref=float(endv[0]), aref=float(endv[1])))
for wl, name in ((False, "p (substrate)"), (True, "n (well)")):
    r = [q for q in rows if q["well"] == wl]
    dL = np.array([q["dL"] for q in r]); da = np.array([q["da"] for q in r])
    print(f"{name}: {len(r)} ghost edges")
    if len(r):
        print("   dL hist [-inf,0,10,20,30,40,50,inf]:", np.histogram(dL, bins=[-999, 0, 10, 20, 30, 40, 50, 999])[0].tolist())
        print("   da hist [-inf,-20,-15,-10,-5,0,5,inf]:", np.histogram(da, bins=[-999, -20, -15, -10, -5, 0, 5, 999])[0].tolist())
pale = [q for q in rows if not q["well"] and q["dL"] >= 30 and q["da"] <= -5]
print("pale p ghosts (dL >= 30, da <= -5):", len(pale))
for q in sorted(pale, key=lambda q: -q["dL"])[:40]:
    print(f"  ({q['x']},{q['y']}) dL {q['dL']:.0f} da {q['da']:.0f} db {q['db']:.0f} L {q['L']:.0f} Lref {q['Lref']:.0f}")
if outp: json.dump(rows, open(outp, "w"))
