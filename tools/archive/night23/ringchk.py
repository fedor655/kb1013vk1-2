"""ringchk.py <work> out.json : darkness of the frame on each of the four sides of every contact window (no-metal photo).
side value = share of rays from the window edge that meet a dark step (L drop) within 7 px."""
import sys, os, json
import numpy as np, cv2
work = sys.argv[1]; tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
nm = np.load(os.path.join(work, "full", "nm.npy"), mmap_mode="r"); H, W = nm.shape[:2]; out = []
for t in tiles:
    n = json.load(open(os.path.join(work, "tiles", t["id"], "netlist.json"))); ox, oy, c = t["ox"], t["oy"], t["core"]
    x1, y1 = min(W, ox + t["size"]), min(H, oy + t["size"])
    lab = cv2.cvtColor(np.ascontiguousarray(nm[oy:y1, ox:x1]), cv2.COLOR_BGR2LAB); L = lab[..., 0].astype(np.int16)
    con = {q["id"]: q for q in n["contacts"]}
    for w in n["windows"]:
        if w["type"] != "contact": continue
        gx, gy = w["cx"] + ox, w["cy"] + oy
        if not (c[0] <= gx < c[2] and c[1] <= gy < c[3]): continue
        xa, ya, xb, yb = int(w["x0"]), int(w["y0"]), int(w["x1"]), int(w["y1"]); core = float(np.median(L[ya:yb + 1, xa:xb + 1])); R = 8
        def side(P):                                    # P: list of rays (list of (x, y))
            v = [min((int(L[y, x]) for x, y in r if 0 <= x < L.shape[1] and 0 <= y < L.shape[0]), default=255) for r in P]
            return float(np.mean([q < 75 for q in v])), float(np.median(v))
        xs = range(xa + 1, max(xa + 2, xb)); ys = range(ya + 1, max(ya + 2, yb))
        s = [side([[(x, ya - k) for k in range(1, R)] for x in xs]), side([[(x, yb + k) for k in range(1, R)] for x in xs]),
             side([[(xa - k, y) for k in range(1, R)] for y in ys]), side([[(xb + k, y) for k in range(1, R)] for y in ys])]
        q = con.get(w["id"], {})
        out.append(dict(x=round(gx, 1), y=round(gy, 1), w=xb - xa + 1, h=yb - ya + 1, area=w["area"], core=core, top=s[0], bottom=s[1], left=s[2], right=s[3], tile=t["id"], id=w["id"], nd=len(q.get("diff", [])), metal=q.get("metal")))
json.dump(out, open(sys.argv[2], "w")); print(len(out), "contacts")
v = np.array([[o[k][1] for k in ("top", "bottom", "left", "right")] for o in out]); mx = v.max(1)
print("max side minimum-L histogram:", np.histogram(mx, bins=[0, 40, 50, 60, 70, 80, 90, 100, 110, 120, 140, 256]))
o = [q for q in out if abs(q["x"] - 8598) < 3 and abs(q["y"] - 1592) < 4]; print(o)
o = [q for q in out if abs(q["x"] - 8600) < 6 and abs(q["y"] - 1549) < 4]; print(o)
