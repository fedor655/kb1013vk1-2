"""devchk.py [nl.json] : every device against the closed strips on both sides of its window (three brightness levels, field pockets recognised) -> out/devchk.json"""
import sys, json, numpy as np, collections
nl = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "chip_netlist.json")); T = nl["transistors"]; tiles = json.load(open("tiles/tiles.json"))["tiles"]; gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
gD = np.load("gcompD.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); H, W = gD.shape; LV = (88, 104, 120)
M = {k: np.load(f"lev_{k}.npy", mmap_mode="r") for k in LV}; P = {k: dict(np.load(f"lev_{k}.npz")) for k in LV}
FL = {}
for k in LV:
    p = P[k]; a = p["st"][:, 4]; f = (p["viol"] >= .3) & (p["olive"] < .1) & (p["th"] > 15.5) | (p["A"] > 130) & (a > 10000) | (a > 10000) & (p["A"] > 124) & (p["olive"] < .1); f[0] = True; FL[k] = f
per = {k: collections.defaultdict(collections.Counter) for k in LV}
for y in range(0, H, 256):
    b = np.asarray(gD[y:y + 256]); mb = b > 0
    for k in LV:
        a = np.asarray(M[k][y:y + b.shape[0], :W]); m = (a > 0) & mb; u, c = np.unique(a[m].astype(np.int64) * 40000000 + b[m], return_counts=True)
        for q, v in zip(u.tolist(), c.tolist()): per[k][q // 40000000][gid.get(q % 40000000, -(q % 40000000))] += v
def snet(k, s):
    c = [(n, v) for n, v in per[k].get(s, {}).items() if n is not None and n >= 0 and v >= 6]
    return max(c, key=lambda q: q[1])[0] if c else None
wins = []
for t in tiles:
    c = t["core"]
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        X, Y = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if c[0] <= X < c[2] and c[1] <= Y < c[3]: wins.append(dict(x=X, y=Y, x0=int(w["x0"] + t["ox"]), y0=int(w["y0"] + t["oy"]), x1=int(w["x1"] + t["ox"]), y1=int(w["y1"] + t["oy"]), type=w["type"]))
for t in T:
    if t["tile"] == "manual": wins.append(dict(x=t["x"], y=t["y"], x0=int(t["x"]) - 3, y0=int(t["y"]) - 3, x1=int(t["x"]) + 4, y1=int(t["y"]) + 4, type="man"))
WC = {k: {} for k in LV}
for w in wins:
    xi, yi = int(round(w["x"])), int(round(w["y"])); w["c"] = {}
    for k in LV:
        q = np.asarray(M[k][max(0, yi - 2):yi + 3, max(0, xi - 2):xi + 3]).ravel(); q = q[q > 0]; v = int(np.bincount(q).argmax()) if len(q) else 0
        if v and P[k]["st"][v, 4] < 4000 or v and w["type"] == "contact" and not FL[k][v]: w["c"][k] = v; WC[k].setdefault(v, w)
        else: w["c"][k] = -1
def ray(w, k, dx, dy, reach):
    S, st = M[k], P[k]["st"]; o = w["c"][k]
    if o > 0: x0, y0, ww, hh = (int(q) for q in st[o][:4]); x1, y1 = x0 + ww, y0 + hh
    else: x0, y0, x1, y1 = w["x0"], w["y0"], w["x1"], w["y1"]
    hits = collections.Counter(); dist = {}; n = (x1 - x0) if dy else (y1 - y0); ps = range(1, max(2, n - 1), max(1, n // 7))
    for p in ps:
        x, y = (x0 + p, y0 - 1 if dy < 0 else y1) if dy else (x0 - 1 if dx < 0 else x1, y0 + p); dark = 0
        for d in range(reach + 3):
            xx, yy = x + dx * d, y + dy * d
            if not (0 <= xx < W and 0 <= yy < H): break
            v = int(S[yy, xx])
            if v == o: continue
            if v == 0: dark += 1; continue
            if st[v, 4] < 12: continue
            if dark: hits[v] += 1; dist.setdefault(v, d)
            break
    if not hits: return None
    v, c = hits.most_common(1)[0]
    return (v, dist[v]) if c * 2 >= len(ps) else None
def side(w, dx, dy):
    last = None
    for k, r in zip(LV, (10, 12, 14)):
        q = ray(w, k, dx, dy, r)
        if q is None: continue
        v = q[0]
        if v in WC[k]:
            ww = WC[k][v]; m = np.asarray(gM[max(0, int(ww["y"]) - 2):int(ww["y"]) + 3, max(0, int(ww["x"]) - 2):int(ww["x"]) + 3]).ravel(); m = m[m > 0]
            return dict(c="C" if ww["type"] == "contact" else "G", k=k, v=v, net=gid.get(int(np.bincount(m).argmax())) if len(m) else None, area=int(P[k]["st"][v, 4]), at=[ww["x"], ww["y"]])
        if FL[k][v]: last = last or dict(c="F", k=k, v=v, net=None, area=int(P[k]["st"][v, 4])); continue
        return dict(c="S", k=k, v=v, net=snet(k, v), area=int(P[k]["st"][v, 4]), A=round(float(P[k]["A"][v]), 1), ol=round(float(P[k]["olive"][v]), 2), vi=round(float(P[k]["viol"][v]), 2), box=[int(z) for z in P[k]["st"][v][:4]])
    return last
grid = collections.defaultdict(list)
for w in wins: grid[(int(w["x"]) // 16, int(w["y"]) // 16)].append(w)
def inrom(x, y): return 2440 < x < 7000 and 4690 < y < 6480
def score(q): return 0 if q is None or q["c"] == "F" else 2 if q["c"] == "C" else 0.5 if q["c"] == "G" else (2 if q["area"] >= 300 else 1)
cnt = collections.Counter(t[k] for t in T for k in "sd"); out = []; why = collections.Counter()
if __name__ == "__main__":
    for t in T:
        x, y = t["x"], t["y"]
        if t["tile"] in ("ROM", "RAM", "IR", "CINV", "TREE") or inrom(x, y): continue
        c = [w for a in (-1, 0, 1) for b in (-1, 0, 1) for w in grid[(int(x) // 16 + a, int(y) // 16 + b)] if w["x0"] - 3 <= x <= w["x1"] + 3 and w["y0"] - 3 <= y <= w["y1"] + 3]
        if not c: why["no window"] += 1; continue
        w = min(c, key=lambda q: ((q["x"] - x) ** 2 + (q["y"] - y) ** 2, q["type"] == "man")); s = {d: side(w, dx, dy) for d, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items()}
        a, b = ("ud", "lr") if t["orient"] == "v" else ("lr", "ud"); sa, sb = min(score(s[a[0]]), score(s[a[1]])), min(score(s[b[0]]), score(s[b[1]])); n = {d: (s[d]["net"] if s[d] else None) for d in s}
        rec = dict(id=t["id"], x=x, y=y, type=t["type"], g=t["g"], s=t["s"], d=t["d"], o=t["orient"], tile=t["tile"], sides=s, nets=[t["g"], t["s"], t["d"]], score=[sa, sb])
        if sb > sa: k = "axis"
        elif sa == 0: k = "open"
        else:
            p, q = n[a[0]], n[a[1]]
            if {p, q} == {t["s"], t["d"]}: why["ok"] += 1; continue
            k = "nonet" if p is None or q is None else "diff"
        why[k] += 1; rec["why"] = k; rec["exp"] = [n["u"], n["d"], n["l"], n["r"]]; out.append(rec)
    print(dict(why)); json.dump(out, open("../out/devchk.json", "w"))
