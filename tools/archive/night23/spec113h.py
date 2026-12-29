"""spec113h.py : everything judged in this round -> out/spec113h.json"""
import json, sys, numpy as np, pickle; sys.path.insert(0, "../t"); from pj import joins, snap
n = "23 Dec: "; M = "M"; sp = json.load(open("../out/spec113g.json", encoding="utf-8")); J = [j for j in sp["joins"] if not (j[0] == "M" and abs(j[1] - 8170) < 3 and abs(j[2] - 4528) < 3) and not (j[1] == 5756 and j[2] == 3153)]
D = json.load(open("../out/spec113f_a.json", encoding="utf-8"))["add_transistors"]; cut = []; drop = []; side = []
# corrections of single gates
for d in D:
    k = (d["x"], d["y"])
    if k == (2350.0, 2470.0): d.update(type="n", s=["S", 2336, 2466], d=["S", 2366, 2471])
    if k == (2350.0, 2493.0): d.update(type="n", s=["S", 2336, 2496], d=["S", 2366, 2494])
    if k == (1647.0, 4931.0): d.update(s=["S", 1652, 4920])
    if k == (1599.5, 4612.0): d.update(type="n")
    if k == (1524.5, 2584.0): d.update(s=["S", 1535, 2571])
D.append(dict(x=1850, y=2660.5, type="n", orient="v", g=["M", 1850, 2660], s=["V", 1850, 2650], d=["S", 1850, 2670], note=n + "gate window without a device (g3.py)"))
side.append([1731, 2650, "d", "V", 1850, 2650, n + "n+ strip y ~2650 from the gate (1731,2650) to the gate (1850,2660), no map shows it"])
# discharge keys of the decoder outputs: the real gate lies between the short strip at the contact and the column strip
keys = [(5077, 3881, 5087.5, 3881, 5065, 3880, 5095), (5153.5, 3881, 5144.5, 3881, 5166, 3881, 5136), (5475.5, 3882.5, 5486, 3882.5, 5463, 3882, 5494), (5540, 3883, 5531, 3883, 5552, 3882, 5522), (6385, 3920.5, 6395.5, 3920.5, 6373, 3920, 6404), (6442, 3921, 6452.5, 3921, 6430, 3921, 6461)]
for fx, fy, gx, gy, cx, cy, col in keys:
    drop.append([fx, fy, 2, n + "short strip between the contact and the gate read as a gate"])
    if gx in (5486, 6395.5): drop.append([gx, gy, 2, n + "drain on the wrong side, added again"])
    a, _ = snap("S", int(fx), int(fy), 5); b, _ = snap("S", int(col), int(gy), 6); c, _ = snap("M", int(round(gx)), int(gy), 6)
    print("key", (gx, gy), a, b, c); D.append(dict(x=gx, y=gy, type="p", orient="h", g=c, s=a, d=b, note=n + "discharge key of a decoder output: gate and one end on the common line")); J.append([M, int(cx), int(cy)] + a + [n + "contact of the discharge key"])
drop.append([4665.5, 1178, 2, n + "ear read as a gate"]); cut.append([6554, 2990, 5, n + "strip bend read as a contact"])
# two gates whose drain was tied to a crossing metal line
for x, y, u, d in ((5927, 4440.5, (5927, 4431), (5927, 4456)), (5926, 4531.5, (5927, 4520), (5926, 4545))):
    drop.append([x, y, 2, n + "drain tied to a crossing line, added again"]); a, _ = snap("S", *u, 5); b, _ = snap("S", *d, 5); c, _ = snap("M", int(x), int(round(y)), 6); print("dev", (x, y), a, b, c); D.append(dict(x=x, y=y, type="p", orient="v", g=c, s=a, d=b, note=n + "series key of a decoder column"))
# strips of sides.py judged by eye
V = json.load(open("../out/smv.json")); ok = [0,3,4,5,6,8,9,11,12,13,14,15,16,17,18,20,21,25,26,27,28,29,31,32,33,34,35,36,37,47,49,50,53,56,57,58]; LM = {}
for i in ok:
    r = V[i]; t, v = r["reg"]; LM.setdefault(t, np.load(f"lev_{t}.npy", mmap_mode="r")); a, b, w, h, _ = r["box"]; q = np.asarray(LM[t][b:b + h, a:a + w]) == v; ys, xs = np.nonzero(q); c = len(xs) // 2; vp = ["V", int(xs[c] + a), int(ys[c] + b)]
    e, lb = snap("S", vp[1], vp[2], 4)
    if e and t in (88, 104) and lb == f"strip{0 if t == 88 else 1}:{v}": vp = e
    for k in r["nets"]:
        for m in k[3]:
            if m[0] == "ct":
                p, _ = snap("M", int(round(m[1])), int(round(m[2])), 9)
                if p: J.append(p + vp + [n + "contact and the strip beside it (sides.py)"])
            else: side.append([m[1], m[2], m[3]] + vp + [n + "strip beside the window (sides.py)"])
J += joins([(M,8191,4532,"S",8175,4532)], n + "contact square whose link to the strip was missed")
J += [[M, 7150, 6729, M, 7206, 6722, n + "the line turns up here"], [M, 6972, 839, M, 7030, 840, n + "one metal line y ~839"], [M, 7030, 840, M, 7080, 840, n + "one metal line y ~839"], [M, 7080, 840, M, 7120, 838, n + "one metal line y ~839"], [M, 9318, 4960, M, 9318, 4900, n + "line along the right edge"], [M, 9318, 4900, M, 9318, 4830, n + "line along the right edge"], [M, 9318, 4830, M, 9318, 4700, n + "line along the right edge"]]
J += joins([(M,2104,860,M,2146,912),(M,3140,1103,M,3166,1106),(M,5756,3153,M,5880,3156),(M,7150,6729,M,7206,6722),(M,8955,2577,"S",8975,2577),(M,9318,4700,M,9318,4560),(M,9318,4560,M,9299,4452),(M,9299,4452,"S",9299,4485),(M,1658,1450,"D",1600,1445),(M,1657,1768,"D",1600,1770)], n + "judged on the photo")
json.dump(dict(joins=J, add_transistors=D, drop_transistors=drop, cross=cut, side_ties=side), open("../out/spec113h.json", "w", encoding="utf-8"), ensure_ascii=False); print({k: len(v) for k, v in dict(J=J, D=D, drop=drop, side=side).items()})
