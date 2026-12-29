import sys, os, json, collections, numpy as np, cv2
tiles = json.load(open("tiles/tiles.json"))["tiles"]; nl = json.load(open("chip_netlist.json")); T = nl["transistors"]
nm = np.load("full/nm.npy", mmap_mode="r"); gm = np.load("gm.npy", mmap_mode="r"); H, W = nm.shape[:2]
grid = collections.defaultdict(list)
for t in T: grid[(int(t["x"]) // 20, int(t["y"]) // 20)].append(t)
def near(x, y, r):
    return any((t["x"] - x) ** 2 + (t["y"] - y) ** 2 <= r * r for a in (-1, 0, 1) for b in (-1, 0, 1) for t in grid[(int(x) // 20 + a, int(y) // 20 + b)])
out = []; cnt = collections.Counter()
for t in tiles:
    n = json.load(open(f"tiles/{t['id']}/netlist.json")); ox, oy, c = t["ox"], t["oy"], t["core"]; x1, y1 = min(W, ox + t["size"]), min(H, oy + t["size"])
    L = cv2.cvtColor(np.ascontiguousarray(nm[oy:y1, ox:x1]), cv2.COLOR_BGR2LAB)[..., 0].astype(np.int16); LM = cv2.cvtColor(np.ascontiguousarray(gm[oy:y1, ox:x1]), cv2.COLOR_BGR2LAB)[..., 0]
    for w in n["windows"]:
        gx, gy = w["cx"] + ox, w["cy"] + oy
        if not (c[0] <= gx < c[2] and c[1] <= gy < c[3]) or w["type"] == "contact": continue
        cnt[w["type"]] += 1
        if near(gx, gy, 9): continue
        xa, ya, xb, yb = int(w["x0"]), int(w["y0"]), int(w["x1"]), int(w["y1"]); R = 8
        def side(P): return float(np.median([min((int(L[y, x]) for x, y in r if 0 <= x < L.shape[1] and 0 <= y < L.shape[0]), default=255) for r in P]))
        xs = range(xa, xb + 1); ys = range(ya, yb + 1)
        s = [side([[(x, ya - k) for k in range(1, R)] for x in xs]), side([[(x, yb + k) for k in range(1, R)] for x in xs]), side([[(xa - k, y) for k in range(1, R)] for y in ys]), side([[(xb + k, y) for k in range(1, R)] for y in ys])]
        core = float(np.median(L[ya:yb + 1, xa:xb + 1])); met = float(np.median(LM[ya:yb + 1, xa:xb + 1]))
        out.append(dict(x=round(gx, 1), y=round(gy, 1), w=xb - xa + 1, h=yb - ya + 1, area=w["area"], core=core, metal=met, ring=max(s), kind=w["type"], tile=t["id"]))
print(cnt, "without a device:", len(out), collections.Counter(o["kind"] for o in out))
ok = [o for o in out if o["ring"] < 85 and o["core"] > 125 and o["metal"] > 140 and not (2440 < o["x"] < 7000 and 4690 < o["y"] < 6480) and o["area"] >= 6]
print("closed frame, bright, under metal, outside the ROM:", len(ok), collections.Counter(o["kind"] for o in ok)); json.dump(ok, open("../out/miss.json", "w"))
print(collections.Counter((o["tile"]) for o in ok).most_common(70)); print(np.histogram([o["area"] for o in ok], bins=[0, 6, 10, 15, 20, 30, 40, 60, 100, 200, 500, 5000]))
