"""closedct.py : every contact window that carries an accepted contact link: is it a closed square of its own on the no-metal photo?  -> out/closedct.json (those that are not)"""
import json, pickle, numpy as np, collections
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); C = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
S = [np.load(f, mmap_mode="r") for f in ("strips.npy", "strips_hi.npy")]; st = [np.load(f)["st"] for f in ("strips_info.npz", "strips_hi_info.npz")]
ok = ~rem & np.isin(E[:, 2].astype(int), (0, 8, 9)); by = collections.defaultdict(list)
for i in np.nonzero(ok)[0]: by[(round(float(E[i, 3])), round(float(E[i, 4])))].append(int(i))
tiles = json.load(open("tiles/tiles.json"))["tiles"]; out = []; n = 0; cl = collections.Counter()
for t in tiles:
    c = t["core"]
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        if w["type"] != "contact": continue
        X, Y = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if not (c[0] <= X < c[2] and c[1] <= Y < c[3]): continue
        L = by.get((round(X), round(Y)), []) or by.get((round(X + .01), round(Y + .01)), [])
        if not L:
            for a in (-1, 0, 1):
                for b in (-1, 0, 1): L = L or by.get((round(X) + a, round(Y) + b), [])
        if not L: continue
        n += 1; x0, y0, x1, y1 = w["x0"] + t["ox"], w["y0"] + t["oy"], w["x1"] + t["ox"], w["y1"] + t["oy"]; res = []
        for k in (0, 1):
            q = np.asarray(S[k][int(Y) - 2:int(Y) + 3, int(X) - 2:int(X) + 3]).ravel(); q = q[q > 0]
            if not len(q): res.append(None); continue
            v = int(np.bincount(q).argmax()); a, b, ww, hh, ar = (int(z) for z in st[k][v]); res.append((a, b, ww, hh, ar))
        def sep(r): return r is not None and r[0] >= x0 - 4 and r[1] >= y0 - 4 and r[0] + r[2] <= x1 + 5 and r[1] + r[3] <= y1 + 5
        s = [sep(r) for r in res]; big = [r is not None and not q for r, q in zip(res, s)]
        cl[(s[0], s[1])] += 1
        if any(s): continue
        nets = sorted({(key[int(E[i, u])][1], gid.get(int(C[int(E[i, u])]))) for i in L for u in (0, 1)}, key=str)
        out.append(dict(x=X, y=Y, box=[x0, y0, x1, y1], area=w["area"], pad=bool(w.get("pad")), lo=res[0], hi=res[1], links=len(L), nets=nets, kinds=sorted({int(E[i, 2]) for i in L})))
print("contacts with links", n, dict(cl), "not closed", len(out)); json.dump(out, open("../out/closedct.json", "w"))
print(collections.Counter(("dark" if o["lo"] is None and o["hi"] is None else "open", o["pad"]) for o in out))
