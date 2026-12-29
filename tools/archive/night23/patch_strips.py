P = "D:/kb1013vk1-2/tools/strips.py"
s = open(P, encoding="utf-8").read()

# 1. mark(): more properties of every area
a = s.index("def mark(work, T, name):"); b = s.index("def usable(info, windows, lab):")
s = s[:a] + '''def mark(work, T, name):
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
    fhi |= flo[par] & (ihi["viol"] >= .3) & (ihi["olive"] < .1)          # a splinter of a field pocket
    return lo, hi, ilo, ihi, flo, fhi


''' + s[b:]

# 2. links(): no field pockets
s = s.replace('''    lo = np.load(os.path.join(work, "strips.npy"), mmap_mode="r"); hi = np.load(os.path.join(work, "strips_hi.npy"), mmap_mode="r")
    ilo = dict(np.load(os.path.join(work, "strips_info.npz"))); ihi = dict(np.load(os.path.join(work, "strips_hi_info.npz")))
    ulo, uhi = usable(ilo, windows, lo), usable(ihi, windows, hi)
    leak = (ilo["A"] > 124) & (ilo["st"][:, 4] > 2500); ulo &= ~leak
    uhi &= ~((ihi["A"] > 125) & (ihi["st"][:, 4] > 2500))
''', '''    lo, hi, ilo, ihi, flo, fhi = load_maps(work)
    ulo, uhi = usable(ilo, windows, lo), usable(ihi, windows, hi)
    leak = ((ilo["A"] > 124) & (ilo["st"][:, 4] > 2500)) | flo; ulo &= ~leak
    uhi &= ~((ihi["A"] > 125) & (ihi["st"][:, 4] > 2500)) & ~fhi
''')

# 3. fill_terminals(): never the field; terminals that end in a scrap are tied to the strip beside the window
a = s.index("def fill_terminals("); b = s.index("def tie_strip_nodes(")
s = s[:a] + '''def fill_terminals(TR, g, work, reach=26, skip=None, halo=(), log=None):
    """Sources / drains against the closed strips next to the window (node ("STRIP", map, label)).
    1. a terminal without any extracted piece takes the strip;
    2. a terminal whose piece is a reflection (halo: node ids) takes the strip instead;
    3. a terminal that ends in a scrap (its component has no metal and no other terminal) is tied to the strip.
    skip(edge) -> True for links that will be removed later (false contacts, dropped pieces).  Returns the three counts."""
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
    for e in g.E:
        if int(e[2]) in (8, 9, 10, 11) or (skip and skip(e)): continue        # conditional links are judged later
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
                if k: g.edge(g.key[t[q]], k, 12, float(t[0]), float(t[1])); n[2] += 1
                continue
            k = strip(t, q)
            if k is None: continue
            n[0 if t[q] < 0 else 1] += 1
            if log is not None and t[q] >= 0: log.append(f"info: ({t[0]},{t[1]}) {'source' if q == 5 else 'drain'}: a reflection replaced by the strip beside the window")
            t[q] = g.node(k)
    return n


''' + s[b:]

# 4. never closed pieces
a = s.index('if __name__ == "__main__":')
s = s[:a] + '''def never_closed(work, tiles, labels, blue=105, share=.5, TS=(88, 96, 104, 112, 120, 128, 136)):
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


''' + s[a:]
open(P, "w", encoding="utf-8").write(s)
print("ok")
