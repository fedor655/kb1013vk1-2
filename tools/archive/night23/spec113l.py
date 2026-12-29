import json, sys, numpy as np; sys.path.insert(0, "../t"); from pj import joins, snap
M = "M"; n = "23 Dec: "; V = json.load(open("../out/smv2.json")); ok = [0,1,2,3,4,9,15,25,30,31,32,33,34,50,65,71,74,79]; J = []; side = []; LM = {}
for i in ok:
    r = V[i]; t, v = r["reg"]; LM.setdefault(t, np.load(f"lev_{t}.npy", mmap_mode="r")); a, b, w, h, _ = r["box"]; ys, xs = np.nonzero(np.asarray(LM[t][b:b + h, a:a + w]) == v); c = len(xs) // 2; vp = ["V", int(xs[c] + a), int(ys[c] + b)]; e, lb = snap("S", vp[1], vp[2], 4)
    if e and t in (88, 104) and lb == f"strip{0 if t == 88 else 1}:{v}": vp = e
    for k in r["nets"]:
        for m in k[3]:
            if m[0] == "ct":
                p, inf = snap("M", int(round(m[1])), int(round(m[2])), 9); print(i, vp, "contact", m[1:3], p, inf)
                if p: J.append(p + vp + [n + "strip between two contacts (sides.py)"])
            else: side.append([m[1], m[2], m[3]] + vp + [n + "strip beside the window (sides.py)"])
J += joins([(M,1574,2352,M,1655,2352),(M,1912,2788,"S",1900,2794),(M,3888,1264,"S",3884,1286),("S",1332,4450,"S",1332,4506),("S",1309,4450,"S",1307,4506),(M,8504,5956,"S",8498,5969)], n + "contact and strip judged on the photo")
J.append([M, 7140, 6737, M, 7206, 6722, n + 'the line turns up here'])
json.dump(dict(joins=J, side_ties=side), open("../out/spec113l.json", "w", encoding="utf-8"), ensure_ascii=False); print(len(J), len(side))
