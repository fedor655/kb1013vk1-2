"""spec113f.py : gates found by g3.py, contacts found by ctg3.py, line ends judged by eye -> out/spec113f.json"""
import json, numpy as np, sys
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
lo, hi, ilo, ihi, flo, fhi = strips.load_maps("."); gp = np.load("gpieceM.npy", mmap_mode="r"); gpD = np.load("gpieceD.npy", mmap_mode="r"); n = "23 Dec: "; J, A, C, X = [], [], [], []; G = json.load(open("../out/g3f.json")); L120 = np.load("lev_120.npy", mmap_mode="r"); P120 = np.load("lev_120.npz")
def lab(k, x, y):
    M = (lo, hi)[k]; bad = (flo, fhi)[k]; q = np.asarray(M[y - 1:y + 2, x - 1:x + 2]).ravel(); q = q[q > 0]
    if len(q) < 4: return None
    v = int(np.bincount(q).argmax()); return None if bad[v] else v
def spt(x, y, dx, dy, r0, reach=22, want=None):
    """first strip point (layer, x, y) from (x, y) in the direction (dx, dy), starting r0 px away"""
    for d in range(r0, r0 + reach):
        for off in (0, 1, -1, 2, -2, 3, -3, 4, -4, 5, -5, 6, -6):
            xx, yy = int(round(x)) + dx * d + (off if dy else 0), int(round(y)) + dy * d + (off if dx else 0)
            for k in (0, 1):
                v = lab(k, xx, yy)
                if v and (ilo if k == 0 else ihi)["st"][v, 4] >= 24 and (want is None or want(k, v)):
                    # one pixel deeper
                    x2, y2 = xx + dx, yy + dy
                    if lab(k, x2, y2) == v: xx, yy = x2, y2
                    return ["S" if k == 0 else "H", xx, yy], v, k
    return None, None, None
def mpt(x, y, rmax=9):
    x, y = int(round(x)), int(round(y))
    for r in range(0, rmax):
        for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r)):
            q = np.asarray(gp[y + dy - 1:y + dy + 2, x + dx - 1:x + dx + 2]).ravel(); q = q[q > 0]
            if len(q) >= 6: return ["M", x + dx, y + dy]
def add(x, y, w, h, ax, why):
    d1, d2 = dict(ud=((0, -1), (0, 1)), lr=((-1, 0), (1, 0)))[ax]; r = (h if ax == "ud" else w) / 2; own = lab(0, int(round(x)), int(round(y))); w_ = lambda k, v: not (k == 0 and v == own)
    a, va, ka = spt(x, y, *d1, int(r) + 3, want=w_); b, vb, kb = spt(x, y, *d2, int(r) + 3, want=w_); m = mpt(x, y); ol = [float((ilo if k == 0 else ihi)["olive"][v]) for v, k in ((va, ka), (vb, kb)) if v]; B = [float((ilo if k == 0 else ihi)["B"][v]) for v, k in ((va, ka), (vb, kb)) if v]
    ty = "n" if any(o > .12 for o in ol) or (B and np.mean(B) > 124) else "p"
    print((x, y), ax, ty, a, b, m, "olive", [round(o, 2) for o in ol], "B", [round(v) for v in B])
    if not (a and b and m): print("   ^^^ incomplete"); return
    A.append(dict(x=x, y=y, type=ty, orient="v" if ax == "ud" else "h", g=m, s=a, d=b, note=n + why))
AX = {5: "ud", 28: "lr", 32: "lr", 56: "ud", 75: "ud", 76: "ud", 77: "lr", 78: "lr", 117: "ud", 119: "ud", 168: "ud", 176: "ud", 188: "lr", 219: "ud", 256: "ud"}
for i in [1,5,7,28,32,35,38,46,56,57,75,76,77,78,87,90,91,92,98,113,114,115,117,119,123,126,128,147,148,163,164,165,166,168,176,183,184,185,188,191,219,225,228,230,238,254,256,268,269,271,284,290,310]:
    q = G[i]; add(q["x"], q["y"], q["w"], q["h"], AX.get(i, q["ax"][0]), "gate window without a device (g3.py)")
# the two other gates of the same cell type, seen on the zooms
for x, y in ((4727, 1272), (6481, 1279)): add(x, y, 8, 4, "lr", "gate window without a device")
json.dump(dict(add_transistors=A), open("../out/spec113f_a.json", "w", encoding="utf-8"), ensure_ascii=False); print(len(A))
