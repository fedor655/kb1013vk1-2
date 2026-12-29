"""pj.py : helper, joins from rough points.  J = [(L1,x1,y1,L2,x2,y2)] -> snapped to the nearest piece pixel with a pure 3x3 surrounding; prints nets"""
import numpy as np, json, sys
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
gp, gpD = np.load("gpieceM.npy", mmap_mode="r"), np.load("gpieceD.npy", mmap_mode="r"); gN, gND = np.load("gnetM.npy", mmap_mode="r"), np.load("gnetD.npy", mmap_mode="r"); lo, hi, ilo, ihi, flo, fhi = strips.load_maps(".")
def snap(L, x, y, r=10):
    if L in "SH":
        for k in ((0, 1) if L == "S" else (1,)):
            M, bad = ((lo, flo), (hi, fhi))[k]
            for d in range(0, r):
                for dx in range(-d, d + 1):
                    for dy in range(-d, d + 1):
                        if max(abs(dx), abs(dy)) != d: continue
                        q = np.asarray(M[y + dy - 1:y + dy + 2, x + dx - 1:x + dx + 2]).ravel(); q = q[q > 0]
                        if len(q) >= 7:
                            v = int(np.bincount(q).argmax())
                            if not bad[v] and (ilo if k == 0 else ihi)["st"][v, 4] >= 24: return ["S" if k == 0 else "H", x + dx, y + dy], f"strip{k}:{v}"
        return None, None
    G = gp if L == "M" else gpD
    for d in range(0, r):
        best = None
        for dx in range(-d, d + 1):
            for dy in range(-d, d + 1):
                if max(abs(dx), abs(dy)) != d: continue
                q = np.asarray(G[y + dy - 1:y + dy + 2, x + dx - 1:x + dx + 2]).ravel(); c = int(G[y + dy, x + dx]); n = int((q == c).sum())
                if c > 0 and n >= (6 if d < 6 else 4) and (best is None or n > best[0]): best = (n, x + dx, y + dy, c)
        if best: return [L, best[1], best[2]], f"net {int((gN if L == 'M' else gND)[best[2], best[1]])} piece {best[3]}"
    return None, None
def joins(J, note):
    out = []
    for a in J:
        p, i = snap(*a[:3]); q, j = snap(*a[3:6]); flag = "" if p and q and i != j else "  <<<<<"
        print(a, "->", p, i, "|", q, j, flag)
        if not flag: out.append(p + q + [note])
    return out
