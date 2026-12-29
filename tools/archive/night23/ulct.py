"""ulct.py : contact squares seen on the no-metal photo that no accepted metal - diffusion link uses -> out/ulct.json (with the strips around them and the metal above)"""
import sys, json, numpy as np, cv2, collections, pickle
sys.path.insert(0, "D:/kb1013vk1-2/tools"); import strips
lo, hi, ilo, ihi, flo, fhi = strips.load_maps("."); st = ilo["st"]; D = pickle.load(open("egraph.pkl", "rb")); E, rem = np.asarray(D["E"]), np.asarray(D["removed"]); key = D["key"]
gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; gM, gD, gp = np.load("gcompM.npy", mmap_mode="r"), np.load("gcompD.npy", mmap_mode="r"), np.load("gpieceM.npy", mmap_mode="r"); nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd"); sdc = collections.Counter(t[k] for t in T for k in "sd")
isM = np.array([isinstance(k, tuple) and len(k) == 3 and k[1] == "M" for k in key]); C = np.load("egraph_comp.npy")
e = E[~rem]; u, v = e[:, 0].astype(int), e[:, 1].astype(int); x_ = (isM[u] != isM[v]); used = e[x_][:, 3:5]; from scipy.spatial import cKDTree
ku = cKDTree(used); dev = cKDTree([(t["x"], t["y"]) for t in T] + [(c["x"], c["y"]) for c in nl["caps"]])
nm = np.load("full/nm.npy", mmap_mode="r"); H, W = min(gp.shape[0], lo.shape[0]), min(gp.shape[1], lo.shape[1]); out = []
cand = np.nonzero((st[:, 2] >= 8) & (st[:, 2] <= 30) & (st[:, 3] >= 8) & (st[:, 3] <= 30) & (st[:, 4] >= 70) & (st[:, 4] >= .62 * st[:, 2] * st[:, 3]) & (ilo["L"] >= 128) & (ilo["A"] <= 126))[0]
print("square-like closed areas", len(cand))
for s in cand.tolist():
    a, b, w, h, n = (int(q) for q in st[s]); cx, cy = a + w / 2 - .5, b + h / 2 - .5
    if a + w >= W or b + h >= H or (2440 < cx < 7000 and 4700 < cy < 6480) or (2560 < cx < 6560 and 1560 < cy < 2520): continue
    if dev.query((cx, cy))[0] < 5: continue
    m = np.asarray(lo[b:b + h, a:a + w]) == s; p = np.asarray(gp[b:b + h, a:a + w])[m]
    if (p > 0).mean() < .55: continue
    d = ku.query_ball_point((cx, cy), max(w, h) / 2 + 4); inside = [i for i in d if abs(used[i][0] - cx) <= w / 2 + 3 and abs(used[i][1] - cy) <= h / 2 + 3]
    q = cv2.cvtColor(np.ascontiguousarray(nm[b:b + h, a:a + w]), cv2.COLOR_BGR2LAB)[m]; L, A, B = (float(np.median(q[:, i])) for i in range(3))
    c = np.asarray(gM[b:b + h, a:a + w])[m]; c = c[c > 0]; mnet = gid.get(int(np.bincount(c).argmax())) if len(c) else None; sides = {}
    for nme, dx, dy in (("u", 0, -1), ("d", 0, 1), ("l", -1, 0), ("r", 1, 0)):
        votes = collections.Counter()
        for off in range(-min(w, h) // 3, min(w, h) // 3 + 1, 2):
            x0, y0 = (int(cx) + off, b - 1 if dy < 0 else b + h) if dy else ((a - 1 if dx < 0 else a + w), int(cy) + off)
            for k in range(0, 9):
                xx, yy = x0 + dx * k, y0 + dy * k
                if not (0 <= xx < W and 0 <= yy < H): break
                z = int(lo[yy, xx])
                if z == s or z == 0: continue
                votes[(0, z) if not flo[z] else (1, int(hi[yy, xx])) if hi[yy, xx] > 0 and not fhi[int(hi[yy, xx])] else (-1, 0)] += 1; break
        if votes:
            k, c_ = votes.most_common(1)[0]
            if k[0] >= 0 and c_ >= 2:
                sx = (ilo if k[0] == 0 else ihi)["st"][k[1]]; bx = [int(z) for z in sx]; mm = np.asarray((lo if k[0] == 0 else hi)[bx[1]:min(H, bx[1] + bx[3]), bx[0]:min(gD.shape[1], bx[0] + bx[2])]); g = np.asarray(gD[bx[1]:min(H, bx[1] + bx[3]), bx[0]:min(gD.shape[1], bx[0] + bx[2])]); g = g[(mm[:g.shape[0], :g.shape[1]] == k[1]) & (g > 0)]
                sides[nme] = dict(map=k[0], lab=k[1], area=bx[4], net=gid.get(int(np.bincount(g).argmax())) if len(g) else None)
    out.append(dict(x=round(cx, 1), y=round(cy, 1), w=w, h=h, px=n, L=L, A=A, B=B, linked=len(inside), metal=mnet, mcnt=cnt.get(mnet, 0), msd=sdc.get(mnet, 0), sides=sides))
un = [o for o in out if not o["linked"]]; print("contact squares under metal", len(out), "linked", len(out) - len(un), "not linked", len(un)); json.dump(un, open("../out/ulct.json", "w")); json.dump(out, open("../out/allct.json", "w"))
par = [o for o in un if any(s["net"] != o["metal"] or s["net"] is None for s in o["sides"].values())]; print("with a strip beside them of another net / without net:", len(par)); print("with no strip beside:", sum(not o["sides"] for o in un))
for o in sorted(par, key=lambda o: (o["y"] // 300, o["x"])): print((o["x"], o["y"]), f"{o['w']}x{o['h']} L{o['L']:.0f} A{o['A']:.0f} B{o['B']:.0f}", "metal", o["metal"], f"({o['mcnt']}/{o['msd']})", {k: (v["net"], cnt.get(v["net"], 0), v["area"]) for k, v in o["sides"].items()})
