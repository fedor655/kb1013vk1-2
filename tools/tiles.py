"""Whole-die processing in overlapping tiles.

Usage:
  python -I tiles.py plan    <work>
  python -I tiles.py prep    <work> [all | id id ...]
  python -I tiles.py extract <work> <overrides.json> [all | id ...] [--jobs N] [--force]
  python -I tiles.py merge   <work> <overrides.json>

<work> holds full/nm.npy and full/m.npy (prep_full.py) and H_global.npy
(metal -> no-metal homography). All coordinates are no-metal full-resolution pixels.

plan     tile grid over the die -> <work>/tiles/tiles.json
prep     per tile: nm.png, m.png (metal warped by the global homography and refined
         by a coarse-to-fine ECC on gradient images), H_tile.npy, reg.json
extract  runs extract.py on every tile; global manual corrections are converted to
         tile coordinates (metal_links/cuts, fix_gates, add/drop/retype_windows)
merge    stitches the tiles: nets are joined where the same diffusion region / metal
         component is seen by two neighbouring tiles in their overlap; each transistor
         is taken from the tile whose core (non-overlap part) holds its centre;
         "joins" and "names" (VDD/VSS) of the global overrides are applied here.
         -> <work>/chip_netlist.json, chip_overview.jpg
"""
import sys, os, json, math, subprocess
from collections import defaultdict, Counter
from concurrent.futures import ThreadPoolExecutor
import numpy as np
import cv2

DIE = (850, 400, 9600, 7400)          # x0, y0, x1, y1 of the die in no-metal pixels
STEP, OVL = 1024, 192
SZ = STEP + OVL
HERE = os.path.dirname(os.path.abspath(__file__))

cmd, work = sys.argv[1], sys.argv[2]
TD = os.path.join(work, "tiles")


def load_plan():
    return json.load(open(os.path.join(TD, "tiles.json")))


def tdir(t):
    return os.path.join(TD, t["id"])


def pick(args, tiles):
    ids, skip = [], False
    for a in args:
        if skip: skip = False; continue
        if a == "--jobs": skip = True; continue
        if a.startswith("--") or a.endswith(".json"): continue
        ids.append(a)
    if not ids or ids == ["all"]:
        return tiles
    return [t for t in tiles if t["id"] in ids]


# ---------------------------------------------------------------------------- plan
def plan():
    nx = math.ceil((DIE[2] - DIE[0] - OVL) / STEP)
    ny = math.ceil((DIE[3] - DIE[1] - OVL) / STEP)
    tiles = []
    for j in range(ny):
        for i in range(nx):
            ox, oy = DIE[0] + i * STEP, DIE[1] + j * STEP
            cx0 = ox if i == 0 else ox + OVL // 2
            cy0 = oy if j == 0 else oy + OVL // 2
            cx1 = ox + SZ if i == nx - 1 else ox + OVL // 2 + STEP
            cy1 = oy + SZ if j == ny - 1 else oy + OVL // 2 + STEP
            tiles.append(dict(id=f"t{j}_{i}", i=i, j=j, ox=ox, oy=oy, size=SZ, core=[cx0, cy0, cx1, cy1]))
    os.makedirs(TD, exist_ok=True)
    json.dump(dict(die=DIE, step=STEP, ovl=OVL, nx=nx, ny=ny, tiles=tiles), open(os.path.join(TD, "tiles.json"), "w"), indent=1)
    print(f"{nx} x {ny} = {len(tiles)} tiles of {SZ} px")


# ---------------------------------------------------------------------------- prep
def grad(im):
    g = cv2.GaussianBlur(cv2.cvtColor(im, cv2.COLOR_BGR2GRAY), (5, 5), 0).astype(np.float32)
    mag = cv2.magnitude(cv2.Sobel(g, cv2.CV_32F, 1, 0), cv2.Sobel(g, cv2.CV_32F, 0, 1))
    return mag / (np.percentile(mag, 99) + 1e-6)


def ecc_refine(gt, gi):
    """warp W (2x3) with gt(x) ~ gi(W x): tile coords -> globally warped metal coords"""
    W = np.eye(2, 3, dtype=np.float32)
    cc, log = None, []
    crit = (cv2.TERM_CRITERIA_EPS | cv2.TERM_CRITERIA_COUNT, 200, 1e-5)
    for sc, mode in ((0.25, cv2.MOTION_TRANSLATION), (0.5, cv2.MOTION_AFFINE), (1.0, cv2.MOTION_AFFINE)):
        t = cv2.resize(gt, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        i = cv2.resize(gi, None, fx=sc, fy=sc, interpolation=cv2.INTER_AREA)
        Ws = W.copy(); Ws[:, 2] *= sc
        try:
            c, Ws = cv2.findTransformECC(t, i, Ws, mode, crit, None, 5)
        except cv2.error:
            log.append(f"fail@{sc}"); break
        Ws = Ws.copy(); Ws[:, 2] /= sc
        lin_ok = np.abs(Ws[:, :2] - np.eye(2)).max() < 0.01
        if not lin_ok or np.abs(Ws[:, 2]).max() > 25:
            log.append(f"reject@{sc}"); break
        W, cc = Ws, float(c); log.append(f"{sc}:{c:.3f}")
    return W, cc, log


def prep_tile(t, nm_mm, m_mm, H):
    out = tdir(t); os.makedirs(out, exist_ok=True)
    ox, oy, s = t["ox"], t["oy"], t["size"]
    nm = np.ascontiguousarray(nm_mm[oy:oy + s, ox:ox + s])
    Tt = np.array([[1, 0, -ox], [0, 1, -oy], [0, 0, 1]], float)
    Hm = Tt @ H                                     # metal full -> tile
    corners = np.float32([[0, 0], [s, 0], [0, s], [s, s]]).reshape(-1, 1, 2)
    src = cv2.perspectiveTransform(corners, np.linalg.inv(Hm)).reshape(-1, 2)
    sx0 = int(max(0, src[:, 0].min() - 60)); sy0 = int(max(0, src[:, 1].min() - 60))
    sx1 = int(min(m_mm.shape[1], src[:, 0].max() + 60)); sy1 = int(min(m_mm.shape[0], src[:, 1].max() + 60))
    sub = np.ascontiguousarray(m_mm[sy0:sy1, sx0:sx1])
    Ts = np.array([[1, 0, sx0], [0, 1, sy0], [0, 0, 1]], float)
    m0 = cv2.warpPerspective(sub, Hm @ Ts, (s, s), flags=cv2.INTER_LINEAR)
    W, cc, log = ecc_refine(grad(nm), grad(m0))
    W3 = np.vstack([W, [0, 0, 1]]).astype(float)
    M = np.linalg.inv(Ts) @ np.linalg.inv(Hm) @ W3       # tile -> metal sub-image coords
    m_al = cv2.warpPerspective(sub, M, (s, s), flags=cv2.INTER_CUBIC | cv2.WARP_INVERSE_MAP)
    cv2.imwrite(os.path.join(out, "nm.png"), nm)
    cv2.imwrite(os.path.join(out, "m.png"), m_al)
    np.save(os.path.join(out, "H_tile.npy"), np.linalg.inv(W3) @ Hm)
    c = np.array([s / 2, s / 2, 1.0]); shift = (W3 @ c - c)[:2]
    info = dict(origin=[ox, oy], cc=cc, shift=[round(float(shift[0]), 2), round(float(shift[1]), 2)], log=log)
    json.dump(info, open(os.path.join(out, "reg.json"), "w"))
    return info


def prep(args):
    tiles = pick(args, load_plan()["tiles"])
    nm_mm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
    m_mm = np.load(os.path.join(work, "full", "m.npy"), mmap_mode="r")
    H = np.load(os.path.join(work, "H_global.npy"))
    for t in tiles:
        info = prep_tile(t, nm_mm, m_mm, H)
        print(t["id"], info["cc"], info["shift"], " ".join(info["log"]), flush=True)


# ---------------------------------------------------------------------------- extract
def tile_overrides(t, G):
    ox, oy, s = t["ox"], t["oy"], t["size"]
    inside = lambda x, y, m=0: ox - m <= x < ox + s + m and oy - m <= y < oy + s + m
    o = {"params": dict(G.get("params", {}), type_by="color", overlays=False)}
    o["params"].update(G.get("tile_params", {}).get(t["id"], {}))
    for key in ("metal_links", "metal_cuts"):
        v = [[x1 - ox, y1 - oy, x2 - ox, y2 - oy] for x1, y1, x2, y2 in G.get(key, [])
             if inside(x1, y1, 20) or inside(x2, y2, 20)]
        if v: o[key] = v
    for key in ("add_windows", "retype_windows"):
        v = [dict(r, x=r["x"] - ox, y=r["y"] - oy) for r in G.get(key, []) if inside(r["x"], r["y"])]
        if v: o[key] = v
    v = [[[x - ox, y - oy] for x, y in poly] for poly in G.get("mask_polys", [])]
    if v: o["mask_polys"] = v
    v = [[[x - ox, y - oy] for x, y in poly] for poly in G.get("nofield_polys", [])]
    if v: o["nofield_polys"] = v
    v = [[x - ox, y - oy] for x, y in G.get("drop_windows", []) if inside(x, y)]
    if v: o["drop_windows"] = v
    v = [dict(f, x=f["x"] - ox, y=f["y"] - oy, s=[f["s"][0], f["s"][1] - ox, f["s"][2] - oy],
              d=[f["d"][0], f["d"][1] - ox, f["d"][2] - oy]) for f in G.get("fix_gates", []) if inside(f["x"], f["y"])]
    if v: o["fix_gates"] = v
    return o


def run_extract(t, G, force):
    out = tdir(t)
    ov = tile_overrides(t, G)
    ovp = os.path.join(out, "overrides.json")
    old = json.load(open(ovp)) if os.path.exists(ovp) else None
    done = os.path.exists(os.path.join(out, "netlist.json"))
    if done and old == ov and not force:
        return t["id"], "cached", 0.0
    json.dump(ov, open(ovp, "w"))
    env = dict(os.environ, OPENBLAS_NUM_THREADS="1", OMP_NUM_THREADS="1", PYTHONIOENCODING="utf-8")
    import time
    t0 = time.time()
    for attempt in range(3):          # the machine is short of commit memory: retry
        r = subprocess.run([sys.executable, "-I", os.path.join(HERE, "extract.py"), out, ovp],
                           capture_output=True, text=True, env=env, encoding="utf-8", errors="replace")
        if r.returncode == 0: break
        time.sleep(3)
    open(os.path.join(out, "extract.log"), "w", encoding="utf-8").write(r.stdout + "\n" + r.stderr)
    if r.returncode != 0 and os.path.exists(ovp):
        os.remove(ovp)                # so that the next run does not take a stale netlist as cached
    return t["id"], ("ok" if r.returncode == 0 else f"FAIL {r.returncode}"), time.time() - t0


def extract(args):
    G = json.load(open(args[0], encoding="utf-8"))
    tiles = pick(args[1:], load_plan()["tiles"])
    jobs = int(args[args.index("--jobs") + 1]) if "--jobs" in args else 2
    force = "--force" in args
    with ThreadPoolExecutor(jobs) as ex:
        for tid, st, dt in ex.map(lambda t: run_extract(t, G, force), tiles):
            print(tid, st, f"{dt:.0f}s", flush=True)


# ---------------------------------------------------------------------------- merge
class UF:
    def __init__(self): self.p = {}
    def find(self, a):
        self.p.setdefault(a, a)
        while self.p[a] != a:
            self.p[a] = self.p[self.p[a]]; a = self.p[a]
        return a
    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb: self.p[rb] = ra


def merge(args):
    G = json.load(open(args[0], encoding="utf-8"))
    pl = load_plan(); tiles = pl["tiles"]
    by_ij = {(t["i"], t["j"]): t for t in tiles}
    uf = UF()
    lab = {}

    def labels(t):
        if t["id"] not in lab:
            z = np.load(os.path.join(tdir(t), "labels.npz"))
            lab[t["id"]] = dict(reg=z["reg"], mreg=z["mreg"], dnet=z["dnet"], mnet=z["mnet"])
        return lab[t["id"]]

    nl = {}
    for t in tiles:
        nl[t["id"]] = json.load(open(os.path.join(tdir(t), "netlist.json")))
        for n in nl[t["id"]]["nets"]:
            uf.find((t["id"], int(n)))
    # stitch neighbours through the middle of their overlap
    stitched = Counter(); edges = []
    for t in tiles:
        for di, dj in ((1, 0), (0, 1)):
            u = by_ij.get((t["i"] + di, t["j"] + dj))
            if not u: continue
            A, B = labels(t), labels(u)
            if di:   # u is to the right
                x0, x1 = u["ox"] + OVL // 2 - 32, u["ox"] + OVL // 2 + 32
                y0, y1 = t["oy"] + 32, t["oy"] + SZ - 32
            else:    # u is below
                y0, y1 = u["oy"] + OVL // 2 - 32, u["oy"] + OVL // 2 + 32
                x0, x1 = t["ox"] + 32, t["ox"] + SZ - 32
            for kind, arr, nets in (("D", "reg", "dnet"), ("M", "mreg", "mnet")):
                a = A[arr][y0 - t["oy"]:y1 - t["oy"], x0 - t["ox"]:x1 - t["ox"]].ravel()
                b = B[arr][y0 - u["oy"]:y1 - u["oy"], x0 - u["ox"]:x1 - u["ox"]].ravel()
                m = (a > 0) & (b > 0)
                na, nb = A[nets][a[m]], B[nets][b[m]]
                ok = (na >= 0) & (nb >= 0)
                pairs = Counter(zip(na[ok].tolist(), nb[ok].tolist()))
                for (p, q), c in pairs.items():
                    if c >= 6:
                        uf.union((t["id"], p), (u["id"], q)); stitched[kind] += 1
                        edges.append([t["id"], p, u["id"], q, kind, c])
        # free labels of rows we no longer need
        for k in [k for k in lab if int(k[1:].split("_")[0]) < t["j"] - 1]:
            del lab[k]

    def owner(x, y):
        for t in tiles:
            c = t["core"]
            if c[0] <= x < c[2] and c[1] <= y < c[3]: return t
        return None

    def net_at(layer, x, y):
        t = owner(x, y)
        if t is None: return None
        L_ = labels(t); lx, ly = int(round(x - t["ox"])), int(round(y - t["oy"]))
        arr, nets = (L_["mreg"], L_["mnet"]) if layer == "M" else (L_["reg"], L_["dnet"])
        v = arr[max(0, ly - 1):ly + 2, max(0, lx - 1):lx + 2].ravel(); v = v[v > 0]
        if not len(v): return None
        n = int(nets[int(np.bincount(v).argmax())])
        return (t["id"], n) if n >= 0 else None

    problems = []
    for l1, x1, y1, l2, x2, y2 in G.get("joins", []):
        a, b = net_at(l1, x1, y1), net_at(l2, x2, y2)
        if a and b: uf.union(a, b)
        else: problems.append(f"join {l1}({x1},{y1})-{l2}({x2},{y2}): nothing there")
    # ROM macro: NAND chains read by rom_extract.py (the array itself is masked out of the
    # generic extraction); gates = word-line metal at each crossing, chain ends = the
    # diffusion just outside the masked array
    rom_tr = []
    rom = G.get("rom")
    if rom:
        base = os.path.dirname(HERE)
        g = json.load(open(os.path.join(base, rom["grid"])))
        bits = np.load(os.path.join(base, rom["bits"]))
        cross = g["crossings"]; R, Cn = bits.shape; pad = rom.get("pad", 10)

        def metal_near(x, y, ux, uy):
            for k in (0, 3, -3, 6, -6, 9, -9):
                for j in (0, 2, -2):
                    r_ = net_at("M", x + k * uy + j * ux, y - k * ux + j * uy)
                    if r_: return r_
            return None
        for c in range(Cn):
            x0_, y0_ = cross[0][c]; x1_, y1_ = cross[-1][c]
            ln = math.hypot(x1_ - x0_, y1_ - y0_); ux, uy = (x1_ - x0_) / ln, (y1_ - y0_) / ln
            top = net_at("D", x0_ - ux * (pad + 5), y0_ - uy * (pad + 5))
            bot = net_at("D", x1_ + ux * (pad + 5), y1_ + uy * (pad + 5))
            cur = ("ROM", c, 0); uf.find(cur)
            if top: uf.union(top, cur)
            else: problems.append(f"rom chain {c}: no diffusion above the array at ({x0_:.0f},{y0_:.0f})")
            seg = 0
            for r in range(R):
                if not bits[r, c]: continue
                x, y = cross[r][c]
                gk = metal_near(x, y, ux, uy)
                if gk is None: problems.append(f"rom ({r},{c}) at ({x:.0f},{y:.0f}): no word-line metal")
                nxt = ("ROM", c, seg + 1); uf.find(nxt)
                rom_tr.append((x, y, gk, cur, nxt)); cur = nxt; seg += 1
            if bot: uf.union(bot, cur)
            else: problems.append(f"rom chain {c}: no diffusion below the array at ({x1_:.0f},{y1_:.0f})")

    names = {}
    for nname, pts in G.get("names", {}).items():
        for l, x, y in pts:
            k = net_at(l, x, y)
            if k: names[uf.find(k)] = nname
            else: problems.append(f"name {nname} at {l}({x},{y}): nothing there")

    gid = {}
    def GID(tid, n):
        if n is None: return None
        r = uf.find((tid, int(n)))
        if r not in gid: gid[r] = len(gid)
        return gid[r]

    def GIDK(k):
        if k is None: return None
        r = uf.find(k)
        if r not in gid: gid[r] = len(gid)
        return gid[r]

    T, C = [], []
    for t in tiles:
        c = t["core"]
        for tr in nl[t["id"]]["transistors"]:
            x, y = tr["x"] + t["ox"], tr["y"] + t["oy"]
            if not (c[0] <= x < c[2] and c[1] <= y < c[3]): continue
            T.append(dict(id=len(T), x=round(x, 1), y=round(y, 1), type=tr["type"], orient=tr["orient"],
                          g=GID(t["id"], tr["g"]), s=GID(t["id"], tr["s"]), d=GID(t["id"], tr["d"]), tile=t["id"]))
        for co in nl[t["id"]]["contacts"]:
            x, y = co["x"] + t["ox"], co["y"] + t["oy"]
            if c[0] <= x < c[2] and c[1] <= y < c[3]:
                C.append(dict(x=round(x, 1), y=round(y, 1), tile=t["id"]))
        for pr in nl[t["id"]]["problems"]:
            # problems quote tile coordinates "(x,y)": re-express them globally
            import re
            def fix(mo):
                gx, gy = int(mo.group(1)) + t["ox"], int(mo.group(2)) + t["oy"]
                return f"({gx},{gy})"
            g = re.sub(r"\((\d+),(\d+)\)", fix, pr)
            m = re.search(r"\((\d+),(\d+)\)", g)
            if m and not (c[0] <= int(m.group(1)) < c[2] and c[1] <= int(m.group(2)) < c[3]): continue
            if not pr.startswith("info"): problems.append(f"{t['id']}: {g}")
    for x, y, gk, a, b in rom_tr:
        T.append(dict(id=len(T), x=round(x, 1), y=round(y, 1), type=rom.get("type", "p"), orient="v",
                      g=GIDK(gk), s=GIDK(a), d=GIDK(b), tile="ROM"))
    nets = {}
    for r, i in gid.items():
        nets[str(i)] = dict(name=names.get(r), port=False)
    for r, nm_ in names.items():
        if r not in gid: gid[r] = len(gid); nets[str(gid[r])] = dict(name=nm_, port=False)
    out = dict(transistors=T, contacts=C, nets=nets, problems=problems,
               stats=dict(transistors=len(T), n=sum(x["type"] == "n" for x in T), p=sum(x["type"] == "p" for x in T),
                          q=sum(x["type"] == "?" for x in T), contacts=len(C), nets=len(nets), stitched=dict(stitched)))
    json.dump(out, open(os.path.join(work, "chip_netlist.json"), "w"), indent=0)
    # debugging aid: which tile-local nets make up each global net, and the stitch edges
    pieces = {}
    for k in list(uf.p):
        if isinstance(k[0], str) and k[0] != "ROM":
            r = uf.find(k)
            if r in gid: pieces.setdefault(str(gid[r]), []).append([k[0], int(k[1])])
    json.dump(dict(pieces=pieces, edges=edges), open(os.path.join(work, "chip_pieces.json"), "w"))
    print(json.dumps(out["stats"]), "problems", len(problems))
    # overview
    nm_mm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r")
    K = 4
    small = cv2.resize(np.ascontiguousarray(nm_mm[::K, ::K]), None, fx=1, fy=1)
    small = (small.astype(np.float32) * 0.6).astype(np.uint8)
    for tr in T:
        col = (60, 60, 255) if tr["type"] == "n" else (255, 160, 60) if tr["type"] == "p" else (0, 255, 255)
        cv2.circle(small, (int(tr["x"] / K), int(tr["y"] / K)), 1, col, -1)
    cv2.imwrite(os.path.join(work, "chip_overview.jpg"), small, [cv2.IMWRITE_JPEG_QUALITY, 88])


if __name__ == "__main__":
    {"plan": lambda: plan(), "prep": lambda: prep(sys.argv[3:]), "extract": lambda: extract(sys.argv[3:]),
     "merge": lambda: merge(sys.argv[3:])}[cmd]()
