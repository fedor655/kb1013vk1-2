"""ends.py : for every net without a source: dead ends of its metal (no contact square and no gate there) and the contact squares on it -> out/ends.json"""
import json, numpy as np, cv2, collections
U = json.load(open("../out/undr.json")); A = json.load(open("../out/allct.json")); gM = np.load("gnetM.npy", mmap_mode="r"); T = json.load(open("chip_netlist.json"))["transistors"]; H, W = gM.shape; by = collections.defaultdict(list)
for o in A: by[o["metal"]].append(o)
gt = collections.defaultdict(list)
for t in T: gt[t["g"]].append((t["x"], t["y"]))
res = []
for u in U:
    if not u["M"]: continue
    x0, y0, x1, y1, px = u["M"]; f = 1
    q = np.asarray(gM[y0:y1 + 1, x0:x1 + 1]) == u["net"]
    # line ends: skeleton by thinning on a half size mask
    k = np.pad(q, 2).astype(np.uint8); k = cv2.morphologyEx(k, cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8)); s = cv2.resize(k, None, fx=.5, fy=.5, interpolation=cv2.INTER_AREA); s = (s > 0).astype(np.uint8)
    sk = s.copy(); prev = None
    while True:                                    # Zhang-Suen
        ch = 0
        for it in (0, 1):
            p = np.pad(sk, 1); P2, P3, P4, P5, P6, P7, P8, P9 = p[:-2, 1:-1], p[:-2, 2:], p[1:-1, 2:], p[2:, 2:], p[2:, 1:-1], p[2:, :-2], p[1:-1, :-2], p[:-2, :-2]
            B = P2.astype(int) + P3 + P4 + P5 + P6 + P7 + P8 + P9; seq = [P2, P3, P4, P5, P6, P7, P8, P9, P2]; C = sum(((seq[i] == 0) & (seq[i + 1] == 1)).astype(int) for i in range(8))
            m = (sk == 1) & (B >= 2) & (B <= 6) & (C == 1) & ((P2 * P4 * P6 == 0) if it == 0 else (P2 * P4 * P8 == 0)) & ((P4 * P6 * P8 == 0) if it == 0 else (P2 * P6 * P8 == 0)); sk[m] = 0; ch += int(m.sum())
        if not ch: break
    p = np.pad(sk, 1).astype(int); nb = sum(p[1 + dy:p.shape[0] - 1 + dy, 1 + dx:p.shape[1] - 1 + dx] for dy in (-1, 0, 1) for dx in (-1, 0, 1) if dy or dx); ys, xs = np.nonzero((sk == 1) & (nb == 1)); E = [(int(x) * 2 - 2 + x0, int(y) * 2 - 2 + y0) for y, x in zip(ys, xs)]
    near = lambda e, L, r: any(abs(e[0] - a) <= r and abs(e[1] - b) <= r for a, b in L)
    ct = [(o["x"], o["y"]) for o in by.get(u["net"], [])]; dead = [e for e in E if not near(e, ct, 12) and not near(e, gt[u["net"]], 12)]
    res.append(dict(net=u["net"], gates=len(u["gates"]), box=u["M"][:4], ends=E, dead=dead, ct=[(o["x"], o["y"], o["linked"], {k: v["net"] for k, v in o["sides"].items()}) for o in by.get(u["net"], [])]))
    print(u["net"], "gates", len(u["gates"]), "box", u["M"][:4], "ends", len(E), "dead", dead[:14], "contacts", [(round(o["x"]), round(o["y"]), o["linked"], {k: v["net"] for k, v in o["sides"].items()}) for o in by.get(u["net"], [])][:6])
json.dump(res, open("../out/ends.json", "w"))
