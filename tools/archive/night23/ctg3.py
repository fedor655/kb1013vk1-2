"""ctg3.py : contact squares without a link for which ulct.py found no strip: strips looked for at higher brightness levels (104, 120, 136) and among the extracted pieces -> out/ct3.json + gallery"""
import json, numpy as np, cv2, collections
U = json.load(open("../out/ulct.json")); T = json.load(open("chip_netlist.json"))["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); gD, gpD = np.load("gcompD.npy", mmap_mode="r"), np.load("gpieceD.npy", mmap_mode="r"); H, W = gD.shape; tiles = json.load(open("tiles/tiles.json"))["tiles"]; sel = []
for o in U:
    x, y = o["x"], o["y"]
    if min(o["w"], o["h"]) < 9 or max(o["w"], o["h"]) > 32 or o["B"] > 130: continue
    if any(v["area"] >= 24 and (v["net"] is None or v["net"] != o["metal"]) for v in o["sides"].values()): continue
    if any(v["net"] == o["metal"] for v in o["sides"].values()): continue
    if 7080 < x < 7095 and 5090 < y < 6470 or 6255 < x < 6330 and 4190 < y < 4660 or 3284 < y < 3360 and o["metal"] is None: continue
    h = 24; x0, y0 = int(x) - h, int(y) - h
    if x0 < 0 or y0 < 0 or x0 + 2 * h >= W or y0 + 2 * h >= H: continue
    L = cv2.cvtColor(np.ascontiguousarray(nm[y0:y0 + 2 * h, x0:x0 + 2 * h]), cv2.COLOR_BGR2LAB); s = {}
    P = np.asarray(gpD[y0:y0 + 2 * h, x0:x0 + 2 * h]); C = np.asarray(gD[y0:y0 + 2 * h, x0:x0 + 2 * h])
    for k, dx, dy in (("u", 0, -1), ("d", 0, 1), ("l", -1, 0), ("r", 1, 0)):
        v = collections.Counter()
        for off in range(-3, 4):
            for d in range(int((o["h"] if dy else o["w"]) / 2) + 2, int((o["h"] if dy else o["w"]) / 2) + 12):
                xx, yy = h + dx * d + (off if dy else 0), h + dy * d + (off if dx else 0)
                if not (0 <= xx < 2 * h and 0 <= yy < 2 * h): break
                if P[yy, xx] > 0 and L[yy, xx, 0] > 88: v[int(P[yy, xx])] += 1; break
        if v and v.most_common(1)[0][1] >= 3:
            p = v.most_common(1)[0][0]; ys, xs = np.nonzero(P == p); q = L[ys, xs]; s[k] = dict(piece=p, key=[tiles[p // 100000]["id"], p % 100000], px=len(xs), net=gid.get(int(C[ys[0], xs[0]])) if C[ys[0], xs[0]] > 0 else None, B=int(np.median(q[:, 2])), A=int(np.median(q[:, 1])))
    o["p"] = s; sel.append(o)
sel.sort(key=lambda o: (o["y"] // 300, o["x"])); json.dump(sel, open("../out/ct3.json", "w")); print(len(sel))
h, z, cols = 22, 2.9, 7; S = int(2 * h * z); per = 84
for p in range(0, len(sel), per):
    q = sel[p:p + per]; R = (len(q) + cols - 1) // cols; im = np.zeros((R * (S + 25), cols * (2 * S + 6), 3), np.uint8)
    for i, o in enumerate(q):
        r, c = divmod(i, cols); x0, y0 = int(o["x"]) - h, int(o["y"]) - h
        for k, a in enumerate((nm, gm)): im[r * (S + 25) + 24:r * (S + 25) + 24 + S, c * (2 * S + 6) + k * (S + 1):c * (2 * S + 6) + k * (S + 1) + S] = cv2.resize(np.ascontiguousarray(a[y0:y0 + 2 * h, x0:x0 + 2 * h]), (S, S), interpolation=cv2.INTER_CUBIC)
        cv2.putText(im, f"{p + i} {o['x']:.0f},{o['y']:.0f} M {o['metal']}({cnt.get(o['metal'], 0)})", (c * (2 * S + 6), r * (S + 25) + 10), cv2.FONT_HERSHEY_SIMPLEX, .34, (0, 255, 255), 1, cv2.LINE_AA)
        cv2.putText(im, " ".join(f"{k}:{v['net']}({cnt.get(v['net'], 0)})B{v['B']}" for k, v in o["p"].items())[:46], (c * (2 * S + 6), r * (S + 25) + 21), cv2.FONT_HERSHEY_SIMPLEX, .31, (150, 255, 150), 1, cv2.LINE_AA)
    cv2.imwrite(f"../out/ct3_{p // per}.png", im); print(f"ct3_{p // per}.png", im.shape)
