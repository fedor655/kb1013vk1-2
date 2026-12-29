"""narrow.py : linked pieces that count as closed only because their area is narrow, by the mean A of the area"""
import numpy as np, json, pickle, collections, cv2
cl = pickle.load(open("closedT.pkl", "rb")); D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
C = np.load("egraph_comp.npy"); gid = {int(k): x for k, x in json.load(open("egraph_gid.json")).items()}
adj = collections.defaultdict(list)
for j in np.nonzero(~rem)[0]: adj[int(E[j, 0])].append(j); adj[int(E[j, 1])].append(j)
term = collections.defaultdict(list)
for t in D["TR"]:
    for q in (5, 6):
        if t[q] >= 0: term[t[q]].append((t[2], round(t[0], 1), round(t[1], 1), "sd"[q - 5]))
gp = np.load("gpieceD.npy", mmap_mode="r"); H, W = gp.shape; tiles = json.load(open("tiles/tiles.json"))["tiles"]; ti = {t["id"]: j for j, t in enumerate(tiles)}; from scipy import ndimage as ndi
want = collections.defaultdict(list); 
for j, k in enumerate(key):
    if len(k) == 3 and k[1] == "D" and k in cl and cl[k][0] and (adj[j] or term[j]):
        T, s, ar, fv, px, ma, fo, th = cl[k]
        if fv >= .15 and fo <= .2: want[k[0]].append((k, j))
out = []
for t in tiles:
    if not want[t["id"]]: continue
    c = t["core"]; a = np.asarray(gp[c[1]:min(H, c[3]), c[0]:min(W, c[2])]); a = np.where(a > 0, a - ti[t["id"]] * 100000, 0); ob = ndi.find_objects(a)
    for k, j in want[t["id"]]:
        if k[2] > len(ob) or ob[k[2] - 1] is None: continue
        s = ob[k[2] - 1]; m = a[s] == k[2]; ys, xs = np.nonzero(m); mm = len(ys) // 2; x0, y0 = s[1].start + c[0], s[0].start + c[1]
        out.append(dict(key=list(k), x=float(xs[mm] + x0), y=float(ys[mm] + y0), px=int(m.sum()), box=[x0, y0, x0 + m.shape[1] - 1, y0 + m.shape[0] - 1], cl=cl[k], closed=f"{cl[k][5]:.0f}/{cl[k][3]:.2f}/{cl[k][7]:.0f}", net=gid.get(int(C[j])), links=[[KINDS[int(E[e, 2])], float(E[e, 3]), float(E[e, 4])] for e in adj[j]], term=term[j]))
out = [o for o in out if o["net"] is not None and o["px"] >= 8]; out.sort(key=lambda o: -o["cl"][5]); json.dump(out, open("../out/narrow.json", "w")); print(len(out), np.histogram([o["cl"][5] for o in out], bins=range(116, 140, 1)))
