"""strips.py : a second, independent marking of the diffusion level (23 Dec 2026).

On the no-metal photo every diffusion strip, contact square and gate window is a bright area closed by a dark outline (the oxide
step).  A closed bright area is one conductor.  mark(work) labels these areas (threshold on L); links(work, ...) tells the
builder (egraph.py) which extracted diffusion pieces lie in the same area and therefore are one strip.

    python strips.py <work>            writes strips.npy / strips_info.npz (T = 88) and strips_hi.npy / strips_hi_info.npz (T = 104)

An area is used when it is not the field (violet: mean A > 130, or huge) and holds no gate window.  Areas that look like a
strip that leaked into the field (A > 124 and > 2500 px) are taken from the stricter marking instead."""
import os, sys, json, collections
import numpy as np

T_LO, T_HI = 88, 104


def mark(work, T, name):
    """<name>.npy = labels, <name>_info.npz = st, mean L / A / B, viol (share of A >= 128), olive (share of B >= 138), th (widest place, px)"""
    import cv2
    nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); H, W = nm.shape[:2]
    L, A, B = (np.empty((H, W), np.uint8) for _ in range(3))
    for y in range(0, H, 512):
        q = cv2.cvtColor(np.ascontiguousarray(nm[y:y + 512]), cv2.COLOR_BGR2LAB)
        L[y:y + 512], A[y:y + 512], B[y:y + 512] = q[..., 0], q[..., 1], q[..., 2]
    n, lab, st, _ = cv2.connectedComponentsWithStats((L >= T).astype(np.uint8), connectivity=4, ltype=cv2.CV_32S)
    np.save(os.path.join(work, name + ".npy"), lab)
    ar = np.maximum(1, st[:, 4]).astype(np.float64); m = [np.zeros(n) for _ in range(5)]; th = np.zeros(n, np.float32)
    for y in range(0, H, 512):
        y1 = min(H, y + 512); f = lab[y:y1].ravel()
        for k, X in enumerate((L, A, B)): m[k] += np.bincount(f, X[y:y1].ravel().astype(np.float32), n)
        m[3] += np.bincount(f[A[y:y1].ravel() >= 128], minlength=n); m[4] += np.bincount(f[B[y:y1].ravel() >= 138], minlength=n)
        a, b = max(0, y - 80), min(H, y1 + 80); d = cv2.distanceTransform((L[a:b] >= T).astype(np.uint8), cv2.DIST_L2, 3)[y - a:y - a + y1 - y].ravel()
        o = np.argsort(f, kind="stable"); g = f[o]; p = np.r_[0, np.nonzero(np.diff(g))[0] + 1]; v = np.maximum.reduceat(d[o], p); th[g[p]] = np.maximum(th[g[p]], v)
    np.savez(os.path.join(work, name + "_info.npz"), st=st, L=m[0] / ar, A=m[1] / ar, B=m[2] / ar, viol=m[3] / ar, olive=m[4] / ar, th=th * 2)
    print(name, "T", T, "areas", n)


def fieldlike(i):
    """bool per area: open field, or a pocket of it closed in by strips and wells (violet, no n+ olive, wider than a strip)"""
    a = i["st"][:, 4]
    f = ((i["viol"] >= .3) & (i["olive"] < .1) & (i["th"] > 15.5)) | ((i["A"] > 130) & (a > 10000)) | ((a > 10000) & (i["A"] > 124) & (i["olive"] < .1))
    f[0] = True
    return f


def parents(lo, hi, n):
    """for every area of the stricter map: the area of the wider map it lies in"""
    out = np.zeros(n, np.int64)
    for y in range(0, hi.shape[0], 512):
        h = np.asarray(hi[y:y + 512]).ravel(); l = np.asarray(lo[y:y + 512]).ravel(); m = h > 0; out[h[m]] = l[m]
    return out


def load_maps(work):
    """both markings with their properties and, per area, "it is a strip, not the field" """
    lo = np.load(os.path.join(work, "strips.npy"), mmap_mode="r"); hi = np.load(os.path.join(work, "strips_hi.npy"), mmap_mode="r")
    ilo = dict(np.load(os.path.join(work, "strips_info.npz"))); ihi = dict(np.load(os.path.join(work, "strips_hi_info.npz")))
    flo, fhi = fieldlike(ilo), fieldlike(ihi); par = parents(lo, hi, len(fhi))
    flo |= (ilo["A"] > 124) & (ilo["st"][:, 4] > 2500)                   # strips that leaked into the field: look at the stricter map
    fhi |= (ihi["A"] > 125) & (ihi["st"][:, 4] > 2500)
    fhi |= flo[par] & (ihi["viol"] >= .3) & (ihi["olive"] < .1)          # a splinter of a field pocket
    return lo, hi, ilo, ihi, flo, fhi


def usable(info, windows, lab):
    """bool per area: a strip (no field, no gate window, no contact square)"""
    st, A = info["st"], info["A"]
    ok = (A <= 130) & (st[:, 4] >= 20) & (st[:, 4] < 1500000)
    ok[0] = False
    for x, y in windows:
        for dx, dy in ((0, 0), (1, 0), (0, 1), (-1, 0), (0, -1)):
            xi, yi = int(round(x + dx)), int(round(y + dy))
            if 0 <= yi < lab.shape[0] and 0 <= xi < lab.shape[1]:
                v = int(lab[yi, xi])
                if v > 0:
                    if st[v, 4] < 4000: ok[v] = False
                    break
    return ok


def links(work, tiles, labels, windows, min_px=8, share=0.6, log=None):
    """[(piece key a, piece key b, x, y)], pieces that span two strips: [(key, [(strip, px), ...], x, y)]
    labels(t) -> {"sreg", "dsub"} of a tile; windows: centres (x, y) of gate windows and contact openings"""
    lo, hi, ilo, ihi, flo, fhi = load_maps(work)
    ulo, uhi = usable(ilo, windows, lo), usable(ihi, windows, hi)
    leak = flo; ulo &= ~leak; uhi &= ~fhi
    BIG = 10 ** 8
    cnt = collections.Counter(); pos = {}; tot = collections.Counter()
    for t in tiles:
        c, ox, oy, tid = t["core"], t["ox"], t["oy"], t["id"]
        L_ = labels(t); x0, y0, x1, y1 = c[0], c[1], min(c[2], lo.shape[1]), min(c[3], lo.shape[0])
        P = L_["sreg"][y0 - oy:y1 - oy, x0 - ox:x1 - ox]; m = (P > 0) & (L_["dsub"][P] >= 0)
        a = np.asarray(lo[y0:y1, x0:x1]).astype(np.int64); b = np.asarray(hi[y0:y1, x0:x1]).astype(np.int64)
        s = np.where(ulo[a], a, np.where((leak[a] | (a == 0)) & uhi[b] & leak[a], b + BIG, 0)); any_ = (a > 0) & m
        k, n = np.unique(P[any_], return_counts=True)
        for p, q in zip(k.tolist(), n.tolist()): tot[(tid, p)] += q
        m &= s > 0
        ys, xs = np.nonzero(m); code = s[m] * 1000000 + P[m]
        u, inv, n = np.unique(code, return_inverse=True, return_counts=True)
        first = np.full(len(u), -1, np.int64); first[inv[::-1]] = np.arange(len(inv))[::-1]
        for q, w, f in zip(u.tolist(), n.tolist(), first.tolist()):
            key = (q // 1000000, tid, q % 1000000); cnt[key] += w; pos[key] = (int(xs[f]) + x0, int(ys[f]) + y0)
    by = collections.defaultdict(list); sp = collections.defaultdict(list)
    for (s, tid, p), w in cnt.items():
        if w >= min_px:
            sp[(tid, p)].append((s, w))
            if w >= share * tot[(tid, p)]: by[s].append((w, tid, p))
    out = []
    for s, v in by.items():
        if len(v) < 2: continue
        v.sort(reverse=True)
        for w, tid, p in v[1:]: out.append(((v[0][1], "D", v[0][2]), (tid, "D", p)) + pos[(s, tid, p)])
    span = [((tid, "D", p), v) + pos[(v[0][0], tid, p)] for (tid, p), v in sp.items() if len(v) >= 2]
    return out, span


def beyond(S, x, y, dx, dy, reach=20):
    """label of the strip met from (x, y) in the direction (dx, dy) after the dark frame of the window (>= 2 of 5 rays), or None"""
    x0, y0 = int(round(x)), int(round(y)); own = int(S[y0, x0]); votes = collections.Counter()
    for off in (-2, -1, 0, 1, 2):
        dark = own == 0
        for k in range(1, reach + 1):
            xx, yy = x0 + dx * k + (off if dy else 0), y0 + dy * k + (off if dx else 0)
            if not (0 <= yy < S.shape[0] and 0 <= xx < S.shape[1]): break
            v = int(S[yy, xx])
            if v == own and own: continue
            if v == 0: dark = True; continue
            if dark: votes[v] += 1
            break
    if not votes: return None
    v, n = votes.most_common(1)[0]
    return v if n >= 2 else None


SCRAP = set()        # strip nodes that only extracted scraps are tied to: no contact openings are looked for there (tie_strip_nodes)


def fill_terminals(TR, g, work, reach=26, skip=None, halo=(), log=None):
    """Sources / drains against the closed strips next to the window (node ("STRIP", map, label)).
    1. a terminal without any extracted piece takes the strip;
    2. a terminal whose piece is a reflection (halo: node ids) takes the strip instead;
    3. a terminal that ends in a scrap (its component has no metal and no other terminal) is tied to the strip.
    skip: bool per edge, links that will be removed later (false contacts, dropped pieces).  Returns the three counts."""
    lo, hi, _, _, flo, fhi = load_maps(work); maps, bad = (lo, hi), (flo, fhi); n = [0, 0, 0]

    def strip(t, q):
        sg = -1 if q == 5 else 1; dx, dy = (0, sg) if t[3] == "v" else (sg, 0)
        for k in (0, 1):
            v = beyond(maps[k], t[0], t[1], dx, dy, reach)
            if v and not bad[k][v]: return ("STRIP", k, v)
        return None
    par = list(range(len(g.key)))

    def find(x):
        while par[x] != x: par[x] = par[par[x]]; x = par[x]
        return x
    for i, e in enumerate(g.E):
        if int(e[2]) in (8, 9, 10, 11) or (skip is not None and skip[i]) or e[0] in halo or e[1] in halo: continue   # 8..11: judged later
        a, b = find(int(e[0])), find(int(e[1]))
        if a != b: par[a] = b
    metal = set()
    for i, k in enumerate(g.key):
        if isinstance(k, tuple) and (len(k) != 3 or k[1] != "D") : metal.add(find(i))
    use = collections.Counter(find(t[q]) for t in TR for q in (4, 5, 6) if t[q] >= 0)
    for t in TR:
        for q in (5, 6):
            if t[q] >= 0 and t[q] not in halo:
                r = find(t[q])
                if use[r] > 1 or r in metal: continue
                k = strip(t, q)
                if k:
                    if k not in g.id: SCRAP.add(k)
                    g.edge(g.key[t[q]], k, 12, float(t[0]), float(t[1])); n[2] += 1
                continue
            k = strip(t, q)
            if k is None: continue
            n[0 if t[q] < 0 else 1] += 1
            if log is not None and t[q] >= 0: log.append(f"info: ({t[0]},{t[1]}) {'source' if q == 5 else 'drain'}: a reflection replaced by the strip beside the window")
            SCRAP.discard(k); t[q] = g.node(k)
    return n


def tie_strip_nodes(work, tiles, labels, g, elem_at, share=0.6, min_px=8, gap=9):
    """the strips used as terminals: extracted pieces inside them, and contact openings whose frame they touch, are tied to them
    (contact openings only for strips a device needs because the extraction has nothing there: a strip that merely runs past a
    contact square of another line must not be tied to it)"""
    use = [k for k in list(g.id) if isinstance(k, tuple) and len(k) == 3 and k[0] == "STRIP"]
    if not use: return 0, 0, []
    M = {k: np.load(os.path.join(work, ("strips.npy", "strips_hi.npy")[k]), mmap_mode="r") for k in {u[1] for u in use} | {0}}
    st = {k: np.load(os.path.join(work, ("strips_info.npz", "strips_hi_info.npz")[k]))["st"] for k in M}
    ids = {k: {u[2] for u in use if u[1] == k} for k in M}; msg = []; np_ = nc_ = 0; linked = collections.Counter()
    for u in use:                       # the same strip found in both markings
        if u[1] == 1:
            x, y, w, h, _ = (int(q) for q in st[1][u[2]]); m = np.asarray(M[1][y:y + h, x:x + w]) == u[2]
            v = np.asarray(M[0][y:y + h, x:x + w])[m]; v = v[v > 0]
            if len(v):
                b = int(np.bincount(v).argmax())
                if b in ids[0]: g.edge(("STRIP", 0, b), u, 12, x + w / 2, y + h / 2)
    for t in tiles:
        c, ox, oy, tid = t["core"], t["ox"], t["oy"], t["id"]
        box = [u for u in use if st[u[1]][u[2], 0] < c[2] and st[u[1]][u[2], 0] + st[u[1]][u[2], 2] > c[0] and st[u[1]][u[2], 1] < c[3] and st[u[1]][u[2], 1] + st[u[1]][u[2], 3] > c[1]]
        if not box: continue
        L_ = labels(t)
        for u in box:
            a, b, w, h, _ = (int(q) for q in st[u[1]][u[2]]); x0, y0, x1, y1 = max(a, c[0]), max(b, c[1]), min(a + w, c[2]), min(b + h, c[3])
            m = np.asarray(M[u[1]][y0:y1, x0:x1]) == u[2]; P = L_["sreg"][y0 - oy:y1 - oy, x0 - ox:x1 - ox]
            q = P[m & (P > 0)]
            if len(q):
                tot = np.bincount(P[P > 0], minlength=int(P.max()) + 1); cn = np.bincount(q, minlength=len(tot))
                for p in np.nonzero(cn)[0]:
                    if cn[p] < min_px or L_["dsub"][p] < 0 or cn[p] < share * tot[p]: continue
                    ys, xs = np.nonzero(m & (P == p)); g.edge(u, (tid, "D", int(p)), 12, float(xs[0] + x0), float(ys[0] + y0)); np_ += 1; linked[u] += 1
    has_piece = collections.Counter(linked)
    for t in tiles:                     # contact openings: only for strips in which no extracted piece was found
        c, ox, oy, tid = t["core"], t["ox"], t["oy"], t["id"]
        if not any(not linked[u] and st[u[1]][u[2], 0] < c[2] + 30 and st[u[1]][u[2], 0] + st[u[1]][u[2], 2] > c[0] - 30 and
                   st[u[1]][u[2], 1] < c[3] + 30 and st[u[1]][u[2], 1] + st[u[1]][u[2], 3] > c[1] - 30 for u in use): continue
        for w_ in json.load(open(os.path.join(work, "tiles", tid, "netlist.json")))["windows"]:
            if w_["type"] != "contact": continue
            X, Y = w_["cx"] + ox, w_["cy"] + oy
            if not (c[0] <= X < c[2] and c[1] <= Y < c[3]): continue
            for k in M:
                if not ids[k]: continue
                hit = collections.Counter(); S = M[k]
                for dx, dy in ((0, -1), (0, 1), (-1, 0), (1, 0)):
                    for off in (-2, 0, 2):
                        if dy: px, py = int(round(X)) + off, (w_["y0"] - 1 if dy < 0 else w_["y1"]) + oy
                        else: px, py = (w_["x0"] - 1 if dx < 0 else w_["x1"]) + ox, int(round(Y)) + off
                        dark = False
                        for s in range(gap + 1):
                            xx, yy = px + dx * s, py + dy * s
                            if not (0 <= yy < S.shape[0] and 0 <= xx < S.shape[1]): break
                            v = int(S[yy, xx])
                            if v == 0: dark = True; continue
                            if dark: hit[(v, dx, dy)] += 1; break
                for (v, dx, dy), n in hit.items():
                    if n < 2 or v not in ids[k] or ("STRIP", k, v) in SCRAP or has_piece[("STRIP", k, v)]: continue
                    mk = elem_at("M", X, Y) or elem_at("M", X + 2, Y) or elem_at("M", X - 2, Y) or elem_at("M", X, Y - 3) or elem_at("M", X, Y + 3)
                    if mk is None: msg.append(f"strip node at the contact ({X:.0f},{Y:.0f}): no metal there"); continue
                    g.edge(mk, ("STRIP", k, v), 0, X, Y); nc_ += 1; linked[("STRIP", k, v)] += 1
                    msg.append(f"info: contact ({X:.0f},{Y:.0f}) tied to the strip beyond its frame ({dx},{dy})")
    for u in use:
        if not linked[u]: x, y, w, h, n = (int(q) for q in st[u[1]][u[2]]); msg.append(f"info: strip node ({x + w // 2},{y + h // 2}) {w}x{h}: only transistor terminals")
    return np_, nc_, msg


def halos(work, tiles, labels, min_px=25, in_field=0.6):
    """Pieces that are no diffusion: grey-green reflections in the open field around contact squares and along well edges (the
    extraction read them as conductors; they joined neighbouring lines, e.g. all rows of the stripe x ~6784).
    A piece counts when >= in_field of its bright pixels lie in the field (one huge violet area of the photo), its median colour is
    between the p+ blue (B <= 111) and the n+ green (B >= 135) and it is thin.  Returns {(tile, "D", id): (px, L, A, B, thickness, box)}"""
    import cv2
    nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); lo = np.load(os.path.join(work, "strips.npy"), mmap_mode="r")
    i = dict(np.load(os.path.join(work, "strips_info.npz"))); field = (i["A"] > 130) & (i["st"][:, 4] > 10000); field[0] = False
    out = {}
    for t in tiles:
        ox, oy, tid = t["ox"], t["oy"], t["id"]; L_ = labels(t); P = L_["sreg"]
        x1, y1 = min(ox + P.shape[1], lo.shape[1]), min(oy + P.shape[0], lo.shape[0]); P = P[:y1 - oy, :x1 - ox]
        s = np.asarray(lo[oy:y1, ox:x1]); m = (P > 0) & (s > 0); k = int(P.max()) + 1
        n = np.bincount(P[m], minlength=k); f = np.bincount(P[m & field[s]], minlength=k); a = np.bincount(P.ravel(), minlength=k)
        cand = [int(p) for p in np.nonzero((n > min_px * .6) & (f > in_field * n) & (a >= min_px))[0] if p > 0 and L_["dsub"][p] >= 0]
        if not cand: continue
        q = cv2.cvtColor(np.ascontiguousarray(nm[oy:y1, ox:x1]), cv2.COLOR_BGR2LAB)
        from scipy import ndimage as ndi
        ob = ndi.find_objects(P)
        for p in cand:
            sl = ob[p - 1]; mk = P[sl] == p; c = np.median(q[sl][mk], 0)
            if not (112 <= c[2] <= 131 and 110 <= c[1] <= 127 and c[0] <= 162): continue
            th = float(cv2.distanceTransform(np.pad(mk, 1).astype(np.uint8), cv2.DIST_L2, 3).max() * 2)
            if th > 12: continue
            out[(tid, "D", p)] = (int(a[p]), float(c[0]), float(c[1]), float(c[2]), round(th, 1), (sl[1].start + ox, sl[0].start + oy, sl[1].stop - 1 + ox, sl[0].stop - 1 + oy))
    return out


def never_closed(work, tiles, labels, blue=105, share=.5, TS=(88, 96, 104, 112, 120, 128, 136)):
    """Extracted diffusion pieces that lie at no brightness level in a closed area of the photo other than the violet field:
    reflections beside contacts and edges, not conductors (all 191 that carried a net were looked at on the photos; the
    exceptions are guard strips of the supply, deep blue: mean B < blue).  Cached per tile in closedT.pkl.
    Returns {(tile, "D", id): (px, L, A, B)}"""
    import cv2, pickle, zlib
    f = os.path.join(work, "closedT2.pkl"); cache = pickle.load(open(f, "rb")) if os.path.exists(f) else {}
    nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); H, W = nm.shape[:2]; out = {}; new = 0
    for t in tiles:
        z = labels(t); P = z["sreg"]; ox, oy, tid = t["ox"], t["oy"], t["id"]; h, w = min(P.shape[0], H - oy), min(P.shape[1], W - ox)
        P = P[:h, :w]; P = np.where(z["dsub"][P] >= 0, P, 0); crc = zlib.crc32(np.ascontiguousarray(P).tobytes())
        if tid not in cache or cache[tid][0] != crc:
            q = cv2.cvtColor(np.ascontiguousarray(nm[oy:oy + h, ox:ox + w]), cv2.COLOR_BGR2LAB); L, A, B = q[..., 0], q[..., 1], q[..., 2]
            K = int(P.max()) + 1; m = P > 0; pm = P[m].astype(np.int64); px = np.bincount(pm, minlength=K); ok_ = np.zeros(K, bool)
            for T in TS:
                n, lab, st, _ = cv2.connectedComponentsWithStats((L >= T).astype(np.uint8), connectivity=4, ltype=cv2.CV_32S); ar = np.maximum(1, st[:, 4])
                fv = np.bincount(lab[A >= 128], minlength=n) / ar; fo = np.bincount(lab[B >= 138], minlength=n) / ar
                dt = cv2.distanceTransform((L >= T).astype(np.uint8), cv2.DIST_L2, 3); th = np.zeros(n, np.float32); np.maximum.at(th, lab.ravel(), dt.ravel())
                good = (fv < .15) | (th * 2 <= 15.5) | (fo > .2); u, c = np.unique(pm * n + lab[m], return_counts=True); p, l = u // n, u % n
                g_ = (l > 0) & good[l] & (c >= share * px[p]); ok_[p[g_]] = True
            mean = [np.bincount(pm, X[m].astype(np.float64), K) / np.maximum(1, px) for X in (L, A, B)]
            cache[tid] = (crc, [(int(a), int(px[a])) + tuple(round(float(v[a]), 1) for v in mean) for a in np.nonzero((px > 0) & ~ok_)[0]]); new += 1
        for a, n, l, a_, b_ in cache[tid][1]:
            if b_ >= blue: out[(tid, "D", a)] = (n, l, a_, b_)
    if new: pickle.dump(cache, open(f, "wb"))
    return out


if __name__ == "__main__":
    mark(sys.argv[1], T_LO, "strips"); mark(sys.argv[1], T_HI, "strips_hi")
