"""rimscan.py <work> amin amax [gallery.png] : diffusion pieces (stitch groups) that match the contact-rim sliver
pattern (no terminals, only contact / pad links, exactly two contact places 20..29 px apart to two different
metal groups) with area in [amin, amax): list + gallery (no-metal photo, the piece in red)."""
import sys, os, json
from collections import defaultdict
import numpy as np, cv2
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; amin, amax = int(sys.argv[2]), int(sys.argv[3]); gal = sys.argv[4] if len(sys.argv) > 4 else None
D = egraph.load(work); key = D["key"]; E = D["E"]; rem = D["removed"]; KINDS = egraph.KINDS
tiles = egraph.tiles_of(work); ar = egraph.piece_areas(work, tiles); w = egraph.terminal_weights(D)
bbs = egraph.piece_bboxes(work, tiles, "D")
ST = KINDS.index("stitch"); ck = (KINDS.index("contact"), KINDS.index("pad"))
par = {}
def find(x):
    r = x
    while par.get(r, r) != r: r = par[r]
    while par.get(x, x) != r: par[x], x = r, par[x]
    return r
inc = defaultdict(list)
for i in range(len(E)):
    if rem[i]: continue
    u, v = int(E[i, 0]), int(E[i, 1])
    if int(E[i, 2]) == ST:
        a, b = find(u), find(v)
        if a != b: par[a] = b
    else: inc[u].append(i); inc[v].append(i)
groups = defaultdict(list)
for n in range(len(key)):
    kk = key[n]
    if isinstance(kk, tuple) and len(kk) == 3 and kk[1] in ("D", "M"): groups[find(n)].append(n)
out = []
for g_, members in groups.items():
    k0 = key[members[0]]
    if k0[1] != "D" or any(w[n] != [0, 0, 0] for n in members): continue
    area = max(ar.get(key[n], 10 ** 9) for n in members)
    if not (amin <= area < amax): continue
    links = [i for n in members for i in inc[n]]
    if not links or any(int(E[i, 2]) not in ck for i in links): continue
    at = defaultdict(set)
    for i in links:
        u, v = int(E[i, 0]), int(E[i, 1]); o = v if find(u) == g_ else u
        at[(round(float(E[i, 3])), round(float(E[i, 4])))].add(find(o))
    if len(at) != 2: continue
    (pa, ma), (pb, mb) = list(at.items())
    if len(ma) != 1 or len(mb) != 1 or ma == mb: continue
    dd = float(np.hypot(pa[0] - pb[0], pa[1] - pb[1]))
    if not (20 <= dd < 30): continue
    bl = [bbs[key[n]] for n in members if key[n] in bbs]
    x0, y0 = min(b[0] for b in bl), min(b[1] for b in bl); x1, y1 = max(b[2] for b in bl), max(b[3] for b in bl)
    th = 0.0
    for n in members:
        kk = key[n]; tt = [t for t in tiles if t["id"] == kk[0]][0]
        s = np.load(os.path.join(work, "tiles", kk[0], "sub.npz"))["sreg"]
        bx0, by0, bx1, by1 = bbs[kk]
        m = (s[by0 - tt["oy"] - 1:by1 - tt["oy"] + 2, bx0 - tt["ox"] - 1:bx1 - tt["ox"] + 2] == kk[2]).astype(np.uint8)
        th = max(th, float(cv2.distanceTransform(m, cv2.DIST_L2, 3).max()))
    out.append((area, k0, pa, pb, (x0, y0, x1, y1), members, th))
out.sort(key=lambda r: r[0])
print(len(out), "pieces")
for r in out: print(f"  area {r[0]} thick {r[6]:.1f} {r[1]} contacts {r[2]} {r[3]} bbox {r[4]}")
if gal and out:
    nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
    tl = []
    T = {t["id"]: t for t in tiles}
    for area, k0, pa, pb, (x0, y0, x1, y1), members, th in out[:48]:
        cx, cy = (pa[0] + pb[0]) // 2, (pa[1] + pb[1]) // 2
        X0, Y0 = cx - 24, cy - 24
        a = np.ascontiguousarray(nm[Y0:Y0 + 48, X0:X0 + 48]).copy(); b = a.copy()
        for n in members:
            kk = key[n]; t = T[kk[0]]
            s = np.load(os.path.join(work, "tiles", kk[0], "sub.npz"))["sreg"]
            sy, sx = Y0 - t["oy"], X0 - t["ox"]
            if sy < 0 or sx < 0: continue
            m = s[sy:sy + 48, sx:sx + 48] == kk[2]
            b[m] = (0, 0, 255)
        c = np.hstack([a, b]); c = cv2.resize(c, None, fx=3, fy=3, interpolation=cv2.INTER_NEAREST)
        cv2.putText(c, f"{cx},{cy} a{area}", (2, 12), cv2.FONT_HERSHEY_SIMPLEX, 0.4, (0, 255, 255), 1)
        tl.append(c)
    while len(tl) % 4: tl.append(np.zeros_like(tl[0]))
    cv2.imwrite(gal, np.vstack([np.hstack(tl[i:i + 4]) for i in range(0, len(tl), 4)])); print("gallery", gal)
