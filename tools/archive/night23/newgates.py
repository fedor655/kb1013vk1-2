"""newgates.py nl.json : every window without a device that looks like a gate: strips of two different nets on opposite sides, nothing but the dark frame / ears on the other two -> out/newg.json"""
import sys, json, numpy as np, collections, runpy, io, contextlib
argv = sys.argv[1]; sys.argv = ["adjchk", argv]
with contextlib.redirect_stdout(io.StringIO()): M = runpy.run_path("../t/adjchk.py")
wins, side, field, wcomp, snet, T, gM, gid, st, inrom, per, S = (M[k] for k in ("wins", "side", "field", "wcomp", "snet", "T", "gM", "gid", "st", "inrom", "per", "S"))
Z = np.load("strips_info.npz"); B, A = Z["B"], Z["A"]
from scipy.spatial import cKDTree
kt = cKDTree([(t["x"], t["y"]) for t in T]); caps = json.load(open(argv)).get("caps", []); kc = cKDTree([(c["x"], c["y"]) for c in caps]) if caps else None
def metal(x, y, r=2):
    m = np.asarray(gM[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]).ravel(); m = m[m > 0]
    return gid.get(int(np.bincount(m).argmax())) if len(m) else None
out = []; cnt = collections.Counter()
for w in wins:
    if inrom(w["x"], w["y"]): continue
    d, i = kt.query((w["x"], w["y"]))
    if d < 5: continue
    if kc is not None and kc.query((w["x"], w["y"]))[0] < 6: continue
    s = {k: side(w, dx, dy, 9) for k, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items()}
    ok = {k: (q is not None and not field[q[0]] and q[0] not in wcomp) for k, q in s.items()}
    ax = [a for a in ("ud", "lr") if ok[a[0]] and ok[a[1]]]
    if not ax: continue
    for a in ax:
        o = "lr" if a == "ud" else "ud"; p, q = s[a[0]][0], s[a[1]][0]
        if p == q: continue
        n1, n2 = snet(p), snet(q); m = metal(int(w["x"]), int(w["y"]))
        if n1 is not None and n1 == n2: cnt["same net"] += 1; continue
        if m is not None and m in (n1, n2) and w["type"] == "contact" and max(w["x1"] - w["x0"], w["y1"] - w["y0"]) >= 8 and min(w["x1"] - w["x0"], w["y1"] - w["y0"]) >= 7: cnt["contact"] += 1; continue
        out.append(dict(x=w["x"], y=w["y"], w=w["x1"] - w["x0"], h=w["y1"] - w["y0"], wt=w["type"], ax=a, other=[ok[o[0]], ok[o[1]]], strips=[int(p), int(q)], nets=[n1, n2], B=[float(B[p]), float(B[q])], A=[float(A[p]), float(A[q])], metal=m, near=round(float(d), 1)))
json.dump(out, open("../out/newg.json", "w")); print(len(out), dict(cnt), collections.Counter((q["wt"], sum(q["other"])) for q in out))
print("regions", collections.Counter((int(q["x"]) // 1000, int(q["y"]) // 1000) for q in out if sum(q["other"]) == 0).most_common(50))
