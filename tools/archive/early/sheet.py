"""sheet.py <work> out.png R K x,y[,net] ... : contact sheet of windows (no-metal | metal with the net painted)"""
import sys, os, json, pickle
import numpy as np, cv2
work, out, R, K = sys.argv[1], sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
pts = [list(map(int, p.split(","))) for p in sys.argv[5:]]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb")); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
rev = {v: k for k, v in gid.items()}
bykey = {}
for i, k in enumerate(D["key"]):
    if k[0] != "ROM": bykey.setdefault(k[0], []).append((i, k))
cells = []
for p in pts:
    x, y = p[0], p[1]; net = p[2] if len(p) > 2 else None
    t = next(t for t in tiles if t["core"][0] <= x < t["core"][2] and t["core"][1] <= y < t["core"][3])
    d = os.path.join(work, "tiles", t["id"]); ox, oy = t["ox"], t["oy"]
    x0, y0 = max(0, x - R - ox), max(0, y - R - oy); x1, y1 = min(t["size"], x + R - ox), min(t["size"], y + R - oy)
    nm = cv2.imread(os.path.join(d, "nm.png"))[y0:y1, x0:x1].copy(); m = cv2.imread(os.path.join(d, "m.png"))[y0:y1, x0:x1].copy()
    if net is not None:
        cid = rev[net]
        z = np.load(os.path.join(d, "sub.npz")); reg, mreg = z["sreg"][y0:y1, x0:x1], z["smreg"][y0:y1, x0:x1]
        dl = [k[2] for i, k in bykey[t["id"]] if k[1] == "D" and comp[i] == cid]
        ml = [k[2] for i, k in bykey[t["id"]] if k[1] == "M" and comp[i] == cid]
        for arr, labs, col in ((mreg, ml, (255, 0, 255)), (reg, dl, (0, 230, 255))):
            mk = np.isin(arr, labs)
            m[mk] = (0.5 * m[mk] + 0.5 * np.array(col)).astype(np.uint8)
    up = lambda a: cv2.resize(a, None, fx=K, fy=K, interpolation=cv2.INTER_CUBIC)
    L, Rr = up(nm), up(m)
    cx, cy = (x - ox - x0) * K, (y - oy - y0) * K
    for im in (L, Rr): cv2.circle(im, (cx, cy), 4 * K, (0, 0, 255), 1)
    c = np.hstack([L, np.full((L.shape[0], 3, 3), 255, np.uint8), Rr])
    cv2.putText(c, f"{x},{y} {t['id']}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (0, 0, 0), 2)
    cv2.putText(c, f"{x},{y} {t['id']}", (4, 14), cv2.FONT_HERSHEY_SIMPLEX, 0.45, (255, 255, 255), 1)
    cells.append(c)
w = max(c.shape[1] for c in cells)
cells = [np.pad(c, ((0, 4), (0, w - c.shape[1]), (0, 0)), constant_values=255) for c in cells]
cv2.imwrite(out, np.vstack(cells)); print(out, len(cells))
