"""gatechk.py <work> netlist out.json : for every extracted device (templates excluded) - frame darkness on four sides, core size and
the width of the diffusion strip beside the window, measured on the no-metal photo across the current direction."""
import sys, os, json, collections
import numpy as np, cv2
work = sys.argv[1]; tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]; nl = json.load(open(sys.argv[2]))
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); H, W = nm.shape[:2]; out = []
TPL = {"ROM", "ROMT", "RAM", "IRT", "CINV"}
def owner(x, y):
    for t in tiles:
        c = t["core"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]: return t
by = collections.defaultdict(list)
for t in nl["transistors"]:
    if str(t.get("tile")).split(":")[0] in TPL or str(t.get("tile")).startswith(("ROM", "RAM", "IRT", "CINV")): continue
    o = owner(t["x"], t["y"])
    if o: by[o["id"]].append(t)
for t in tiles:
    if not by[t["id"]]: continue
    ox, oy = t["ox"], t["oy"]; x1, y1 = min(W, ox + t["size"]), min(H, oy + t["size"])
    L = cv2.cvtColor(np.ascontiguousarray(nm[oy:y1, ox:x1]), cv2.COLOR_BGR2LAB)[..., 0].astype(np.int16); h, w = L.shape
    for d in by[t["id"]]:
        cx, cy = int(round(d["x"] - ox)), int(round(d["y"] - oy)); 
        if not (30 < cx < w - 30 and 30 < cy < h - 30): continue
        # bright core around the centre: connected pixels brighter than the local threshold
        P = L[cy - 28:cy + 29, cx - 28:cx + 29]; c0 = int(P[26:31, 26:31].max()); thr = max(95, int(0.72 * c0))
        lab_n, lab = cv2.connectedComponents((P >= thr).astype(np.uint8), connectivity=4); y_, x_ = np.unravel_index(np.argmax(P[26:31, 26:31]), (5, 5)); k = lab[26 + y_, 26 + x_]
        if k == 0: out.append(dict(id=d["id"], x=d["x"], y=d["y"], bad="no core", c0=c0)); continue
        m = lab == k; ys, xs = np.nonzero(m); bx = (int(xs.min()) - 28, int(ys.min()) - 28, int(xs.max()) - 28, int(ys.max()) - 28)
        # frame: min L within 7 px beyond the core box on each side
        def side(pts): return float(np.median([min((int(L[cy + yy, cx + xx]) for xx, yy in r if 0 <= cy + yy < h and 0 <= cx + xx < w), default=255) for r in pts]))
        xs_ = range(bx[0], bx[2] + 1); ys_ = range(bx[1], bx[3] + 1); s = dict(T=side([[(x, bx[1] - q) for q in range(1, 8)] for x in xs_]), B=side([[(x, bx[3] + q) for q in range(1, 8)] for x in xs_]), L=side([[(bx[0] - q, y) for q in range(1, 8)] for y in ys_]), R=side([[(bx[2] + q, y) for q in range(1, 8)] for y in ys_]))
        # strip width beside the window: from the axis go out until the dark edge line (L < 75)
        def strip(u, axis):                       # u: offset along the current direction
            r = 0
            for sg in (-1, 1):
                q = 0
                while q < 27:
                    xx, yy = (cx + u, cy + sg * q) if axis == "h" else (cx + sg * q, cy + u)
                    if not (0 <= xx < w and 0 <= yy < h) or L[yy, xx] < 78: break
                    q += 1
                r += q
            return r
        ax = d["orient"]; half = (bx[2] - bx[0] + 1) / 2 if ax == "h" else (bx[3] - bx[1] + 1) / 2
        sw = [strip(int(sg * (half + k_)), ax) for sg in (-1, 1) for k_ in (7, 9, 11)]
        cw = (bx[3] - bx[1] + 1) if ax == "h" else (bx[2] - bx[0] + 1); cl = (bx[2] - bx[0] + 1) if ax == "h" else (bx[3] - bx[1] + 1)
        out.append(dict(id=d["id"], x=d["x"], y=d["y"], type=d["type"], orient=ax, tile=d["tile"], c0=c0, core=bx, area=int(m.sum()), cw=cw, cl=cl, sl=float(np.median(sw[:3])), sr=float(np.median(sw[3:])), ring=s))
json.dump(out, open(sys.argv[3], "w")); print(len(out), "devices;", sum("bad" in o for o in out), "without a core")
g = [o for o in out if "bad" not in o]; mx = np.array([max(o["ring"].values()) for o in g]); print("open side histogram:", np.histogram(mx, bins=[0, 50, 60, 70, 80, 90, 100, 120, 256]))
r = np.array([o["cw"] / max(1, min(o["sl"] or 99, o["sr"] or 99)) for o in g]); print("core width / strip width:", np.histogram(r, bins=[0, .2, .3, .4, .5, .6, .7, .8, .9, 1, 1.2, 1.5, 2, 3, 100]))
print("core width hist:", np.histogram([o["cw"] for o in g], bins=[0, 3, 4, 5, 6, 7, 8, 9, 10, 12, 15, 20, 40, 100]))
for i in (5885, 5881, 1483, 1501, 1505, 1481, 1497, 877, 881, 1479, 1480, 1477, 1478): print(next((o for o in out if o["id"] == i), None))
