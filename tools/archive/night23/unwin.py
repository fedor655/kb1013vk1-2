"""unwin.py nl.json : small closed bright areas of the no-metal photo that are no known window, but have strips of different nets on two opposite sides -> out/unwin.json"""
import sys, json, numpy as np, collections, runpy, io, contextlib
argv = sys.argv[1]; which = sys.argv[2] if len(sys.argv) > 2 else "strips"; sys.argv = ["adjchk", argv]
with contextlib.redirect_stdout(io.StringIO()): M = runpy.run_path("../t/adjchk.py")
wins, side, field, wcomp, snet, T, gM, gid, inrom, S = (M[k] for k in ("wins", "side", "field", "wcomp", "snet", "T", "gM", "gid", "inrom", "S")); st = M["st"]
from scipy.spatial import cKDTree
import cv2
kt = cKDTree([(t["x"], t["y"]) for t in T]); kw = cKDTree([(w["x"], w["y"]) for w in wins]); nm = np.load("full/nm.npy", mmap_mode="r")
if which != "strips":
    S2 = np.load("strips_hi.npy", mmap_mode="r"); st2 = np.load("strips_hi_info.npz")["st"]
else: S2, st2 = S, st
H, W = gM.shape
def metal(x, y, r=2):
    m = np.asarray(gM[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]).ravel(); m = m[m > 0]
    return gid.get(int(np.bincount(m).argmax())) if len(m) else None
out = []
for v in range(1, len(st2)):
    x0, y0, w, h, a = (int(q) for q in st2[v]); 
    if a < 3 or a > 330 or max(w, h) > 40 or x0 < 1290 or y0 < 780 or y0 + h > H - 20 or x0 + w > W - 60: continue
    x, y = x0 + w / 2 - .5, y0 + h / 2 - .5
    if inrom(x, y) or (2600 < x < 6650 and 1534 < y < 2776): continue
    if kt.query((x, y))[0] < 6 or kw.query((x, y))[0] < 5: continue
    if a < .35 * w * h: continue
    q = dict(x0=x0, y0=y0, x1=x0 + w, y1=y0 + h, c=(v if which == "strips" else -5), x=x, y=y)
    s = {k: side(q, dx, dy, 9) for k, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items()}
    ok = {k: (z is not None and not field[z[0]] and z[0] not in wcomp and st[z[0], 4] >= 20) for k, z in s.items()}
    for ax in ("ud", "lr"):
        if not (ok[ax[0]] and ok[ax[1]]): continue
        p, r = s[ax[0]][0], s[ax[1]][0]
        if p == r: continue
        n1, n2 = snet(p), snet(r); m = metal(int(x), int(y))
        if n1 is not None and n1 == n2: continue
        L = float(np.median(cv2.cvtColor(np.array(nm[y0:y0 + h, x0:x0 + w]), cv2.COLOR_BGR2LAB)[..., 0]))
        o = "lr" if ax == "ud" else "ud"; out.append(dict(x=x, y=y, w=w, h=h, ax=ax, nets=[n1, n2], metal=m, L=L, other=int(ok[o[0]]) + int(ok[o[1]])))
json.dump(out, open("../out/unwin.json", "w")); print(len(out), collections.Counter((q["other"], int(q["L"]) // 20 * 20) for q in out))
out.sort(key=lambda q: (q["other"], -q["L"])); open("../out/unwin.txt", "w").write(" ".join(f"{q['x']:.0f},{q['y']:.0f}" for q in out))
for i, q in enumerate(out[:150]): print(i, (q["x"], q["y"]), f"{q['w']}x{q['h']}", q["ax"], "M", q["metal"], q["nets"], "L", round(q["L"]), "o", q["other"])
