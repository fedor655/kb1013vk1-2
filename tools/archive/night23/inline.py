"""windows typed 'contact' (no device there) that sit in the middle of a strip: strips across the dark frame on two opposite sides -> out/inline.json"""
import sys, json, numpy as np, collections, runpy
sys.argv = ["adjchk", sys.argv[1]]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): M = runpy.run_path("../t/adjchk.py")
wins, side, field, wcomp, snet, T, gM, gid, st, inrom = (M[k] for k in ("wins", "side", "field", "wcomp", "snet", "T", "gM", "gid", "st", "inrom"))
from scipy.spatial import cKDTree
kt = cKDTree([(t["x"], t["y"]) for t in T]); R = np.load("../out/wincol.npy"); kr = cKDTree(R[:, :2])
gates = np.array([kt.query(r[:2])[0] < 5 for r in R]) & (np.minimum(R[:, 2], R[:, 3]) >= 4); G = R[gates]; kg = cKDTree(G[:, :2])
C = R[(R[:, 4] == 0) & ~gates]; kc = cKDTree(C[:, :2]); out = []
for w in wins:
    if inrom(w["x"], w["y"]): continue
    d, i = kt.query((w["x"], w["y"]))
    if d < 6: continue
    s = {k: side(w, dx, dy, 9) for k, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items()}
    ok = {k: (q is not None and not field[q[0]] and q[0] not in wcomp) for k, q in s.items()}
    ax = [a for a in ("ud", "lr") if ok[a[0]] and ok[a[1]]]
    if len(ax) != 1: continue
    o = "lr" if ax[0] == "ud" else "ud"
    if ok[o[0]] or ok[o[1]]: continue
    j = kr.query((w["x"], w["y"]))[1]; L = R[j, 5]; ng = kg.query((w["x"], w["y"]), 8)[1]; nc = kc.query((w["x"], w["y"]), 9)[1][1:]
    Lg, Lc = float(np.median(G[ng, 5])), float(np.median(C[nc, 5])); Bg, Bc = float(np.median(G[ng, 7])), float(np.median(C[nc, 7]))
    m = np.asarray(gM[max(0, int(w["y"]) - 2):int(w["y"]) + 3, max(0, int(w["x"]) - 2):int(w["x"]) + 3]).ravel(); m = m[m > 0]
    out.append(dict(x=w["x"], y=w["y"], w=w["x1"] - w["x0"], h=w["y1"] - w["y0"], ax=ax[0], strips=[int(s[ax[0][0]][0]), int(s[ax[0][1]][0])], nets=[snet(s[ax[0][0]][0]), snet(s[ax[0][1]][0])], metal=gid.get(int(np.bincount(m).argmax())) if len(m) else None, L=float(L), A=float(R[j, 6]), B=float(R[j, 7]), Lg=Lg, Lc=Lc, Bg=Bg, Bc=Bc))
json.dump(out, open("../out/inline.json", "w"))
print("in-line contacts", len(out)); same = sum(1 for q in out if q["nets"][0] == q["nets"][1] == q["metal"]); print("all three one net", same)
print("across vs along", collections.Counter(((q["w"] > q["h"] + 2) if q["ax"] == "ud" else (q["h"] > q["w"] + 2)) for q in out))
