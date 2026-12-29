"""orphan.py : metal that the netlist does not use.  a) extracted metal pieces without any node (no gate, no contact) -> out/orph.json ; b) metal seen only by the second map -> out/lost.json"""
import numpy as np, cv2, json, collections, pickle
gp = np.load("gpieceM.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); R = np.load("met_llr.npy", mmap_mode="r"); H, W = min(gp.shape[0], gM.shape[0], R.shape[0]), min(gp.shape[1], gM.shape[1], R.shape[1])
P, M, r = np.asarray(gp[:H, :W]), np.asarray(gM[:H, :W]), np.asarray(R[:H, :W]); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; T = json.load(open("chip_netlist.json"))["transistors"]
tiles = json.load(open("tiles/tiles.json"))["tiles"]; wins = []
for t in tiles:
    c = t["core"]
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        X, Y = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if c[0] <= X < c[2] and c[1] <= Y < c[3]: wins.append((X, Y, w["type"]))
wx = np.array([(w[0], w[1]) for w in wins]); wi = np.clip(wx.round().astype(int), 0, [W - 1, H - 1])
def inst(m, name, amin):
    n, lb, st, _ = cv2.connectedComponentsWithStats(m.astype(np.uint8), connectivity=8, ltype=cv2.CV_32S); out = []; hit = collections.defaultdict(list)
    for i, v in enumerate(lb[wi[:, 1], wi[:, 0]].tolist()):
        if v > 0: hit[v].append((round(wins[i][0]), round(wins[i][1]), wins[i][2]))
    for v in np.nonzero(st[:, 4] >= amin)[0]:
        if v == 0: continue
        a, b, w, h, ar = (int(q) for q in st[v]); X0, Y0, X1, Y1 = max(0, a - 5), max(0, b - 5), min(W, a + w + 5), min(H, b + h + 5); k = (lb[Y0:Y1, X0:X1] == v).astype(np.uint8); d = cv2.dilate(k, np.ones((9, 9), np.uint8)) > 0
        q = M[Y0:Y1, X0:X1][d]; u, c = np.unique(q[q > 0], return_counts=True); ys, xs = np.nonzero(k); th = float(cv2.distanceTransform(np.pad(k, 1), cv2.DIST_L2, 3).max() * 2); i = len(xs) // 2
        out.append(dict(x=int(xs[i] + X0), y=int(ys[i] + Y0), box=[a, b, w, h], px=ar, th=round(th, 1), near=sorted({gid.get(int(z), -int(z)) for z, e in zip(u, c) if e >= 3}), win=hit.get(v, [])[:12], llr=round(float(r[Y0:Y1, X0:X1][k > 0].mean()), 1)))
    json.dump(out, open(f"../out/{name}.json", "w")); return out, lb
o, _ = inst((P > 0) & (M <= 0), "orph", 40); print("orphan metal:", len(o), "with windows on them", sum(bool(q["win"]) for q in o), "long (>= 40 px)", sum(max(q["box"][2:]) >= 40 for q in o))
ins = lambda q: 1170 < q["x"] < 9330 and 640 < q["y"] < 7160
for q in sorted([q for q in o if ins(q)], key=lambda q: -q["px"])[:60]: print(q["px"], (q["x"], q["y"]), q["box"], "th", q["th"], "llr", q["llr"], "near", q["near"][:4], "win", q["win"][:5])
m = ((P <= 0) & (r > 3)).astype(np.uint8); m = cv2.morphologyEx(m, cv2.MORPH_OPEN, np.ones((4, 4), np.uint8)); l, _ = inst(m > 0, "lost", 40); l = [q for q in l if ins(q)]; print("seen only by the second map:", len(l))
for q in sorted(l, key=lambda q: -q["px"])[:40]: print(q["px"], (q["x"], q["y"]), q["box"], "th", q["th"], "llr", q["llr"], "near", q["near"][:4], "win", q["win"][:4])
