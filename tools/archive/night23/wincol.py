"""colour of every window on the no-metal photo -> out/wincol.npz (x,y,w,h,type,L,A,B,std, relative to local gates / contacts)"""
import json, numpy as np, cv2
nm = np.load("full/nm.npy", mmap_mode="r"); tiles = json.load(open("tiles/tiles.json"))["tiles"]; R = []
for t in tiles:
    c = t["core"]; ox, oy = t["ox"], t["oy"]
    x0, y0, x1, y1 = c[0] - 30, c[1] - 30, c[2] + 30, c[3] + 30; x0 = max(0, x0); y0 = max(0, y0)
    q = cv2.cvtColor(np.ascontiguousarray(nm[y0:y1, x0:x1]), cv2.COLOR_BGR2LAB).astype(np.int16)
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        X, Y = w["cx"] + ox, w["cy"] + oy
        if not (c[0] <= X < c[2] and c[1] <= Y < c[3]): continue
        a, b, d, e = int(w["x0"] + ox), int(w["y0"] + oy), int(w["x1"] + ox), int(w["y1"] + oy); ex = 2 if d - a > 8 else 1; ey = 2 if e - b > 8 else 1
        p = q[b + ey - y0:e - ey - y0, a + ex - x0:d - ex - x0].reshape(-1, 3)
        if len(p) < 4: p = q[b - y0:e - y0, a - x0:d - x0].reshape(-1, 3)
        if len(p) == 0: continue
        m = np.median(p, 0); s = p[:, 0].std(); lo = np.percentile(p[:, 0], 10)
        R.append((X, Y, d - a, e - b, {"gate": 1, "contact": 0}.get(w["type"], 2), m[0], m[1], m[2], s, lo, w["area"]))
R = np.array(R, np.float32); np.save("../out/wincol.npy", R); print(R.shape)
g = R[R[:, 4] == 1]; c = R[R[:, 4] == 0]
for n, q in (("gates", g), ("contacts", c)): print(n, len(q), "L A B std lo p10/50/90", [np.percentile(q[:, k], (10, 50, 90)).round(1).tolist() for k in (5, 6, 7, 8, 9)])
