"""ctshape.py : shape and colour of every contact window that carries an accepted link -> out/ctshape.json; short strips read as contacts stand out by colour"""
import json, pickle, numpy as np, collections, cv2
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); C = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
S = np.load("strips.npy", mmap_mode="r"); st = np.load("strips_info.npz")["st"]; nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r")
ok = ~rem & np.isin(E[:, 2].astype(int), (0, 8, 9)); by = collections.defaultdict(list)
for i in np.nonzero(ok)[0]: by[(round(float(E[i, 3])), round(float(E[i, 4])))].append(int(i))
tiles = json.load(open("tiles/tiles.json"))["tiles"]; out = []
for t in tiles:
    c = t["core"]
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        if w["type"] != "contact": continue
        X, Y = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if not (c[0] <= X < c[2] and c[1] <= Y < c[3]): continue
        L = []
        for a in (0, -1, 1):
            for b in (0, -1, 1): L = L or by.get((round(X) + a, round(Y) + b), [])
        if not L: continue
        q = np.asarray(S[int(Y) - 2:int(Y) + 3, int(X) - 2:int(X) + 3]).ravel(); q = q[q > 0]
        if not len(q): continue
        v = int(np.bincount(q).argmax()); x, y, ww, hh, ar = (int(z) for z in st[v])
        if ar > 4000: out.append(dict(x=X, y=Y, w=ww, h=hh, area=ar, big=True)); continue
        m = np.asarray(S[y:y + hh, x:x + ww]) == v; lab = cv2.cvtColor(np.ascontiguousarray(nm[y:y + hh, x:x + ww]), cv2.COLOR_BGR2LAB)[m].astype(int)
        core = cv2.erode(m.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool); p = cv2.cvtColor(np.ascontiguousarray(nm[y:y + hh, x:x + ww]), cv2.COLOR_BGR2LAB)[core].astype(int) if core.sum() > 8 else lab
        thick = float(cv2.distanceTransform(np.pad(m, 1).astype(np.uint8), cv2.DIST_L2, 3).max() * 2)
        out.append(dict(x=X, y=Y, w=ww, h=hh, area=ar, thick=round(thick, 1), L=int(np.median(p[:, 0])), A=int(np.median(p[:, 1])), B=int(np.median(p[:, 2])), b25=int(np.percentile(p[:, 2], 20)), strip_p=round(float(((p[:, 2] <= 109) & (p[:, 1] <= 122)).mean()), 2), strip_n=round(float((p[:, 2] >= 131).mean()), 2), nets=sorted({gid.get(int(C[int(E[i, u])])) for i in L for u in (0, 1)}, key=str), pad=bool(w.get("pad")), fill=round(ar / (ww * hh), 2)))
json.dump(out, open("../out/ctshape.json", "w")); print(len(out), "big", sum(o.get("big", False) for o in out))
o = [q for q in out if not q.get("big")]
print("strip_p hist", np.histogram([q["strip_p"] for q in o], bins=[0, .05, .1, .2, .3, .4, .5, .7, .9, 1.01])[0]); print("strip_n hist", np.histogram([q["strip_n"] for q in o], bins=[0, .05, .1, .2, .3, .4, .5, .7, .9, 1.01])[0])
print("thick", np.histogram([q["thick"] for q in o], bins=[0, 5, 6, 7, 8, 9, 10, 11, 12, 14, 20, 60])[0])
for x, y in ((5873, 956), (2117, 3762), (2117, 3808), (2408, 4223), (7648, 5496), (7617, 6244), (7616, 6290), (7616, 6596), (6520, 6912), (2118, 3744), (1804, 1562), (7616, 6271), (8275, 6466)):
    q = [r for r in o if abs(r["x"] - x) < 5 and abs(r["y"] - y) < 5]; print((x, y), q[0] if q else None)
