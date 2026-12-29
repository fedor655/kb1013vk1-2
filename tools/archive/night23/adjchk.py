"""adjchk.py nl.json : independent check of contacts and gates against the closed strips of the no-metal photo (strips.npy)
contact: every strip next to the opening (across its dark frame) must be the net of the metal in the opening
gate:    the strips on the two sides of the window must be the source and the drain
writes out/adj_contacts.json, out/adj_gates.json"""
import sys, json, numpy as np, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; opt = dict(a.split("=", 1) for a in sys.argv[2:] if "=" in a)
tiles = json.load(open("tiles/tiles.json"))["tiles"]; gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
S = np.load("strips.npy", mmap_mode="r"); Z = np.load("strips_info.npz"); st, A, Lm = Z["st"], Z["A"], Z["L"]
gD = np.load("gcompD.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); H, W = gD.shape
field = (A > 130) | ((st[:, 4] > 10000) & (A > 124)); field[0] = True
per = collections.defaultdict(collections.Counter)
for y in range(0, H, 256):
    y1 = min(H, y + 256); a = np.asarray(S[y:y1, :W]); b = np.asarray(gD[y:y1, :W]); m = (a > 0) & (b > 0)
    k, c = np.unique(a[m].astype(np.int64) * 40000000 + b[m], return_counts=True)
    for u, v in zip(k.tolist(), c.tolist()): per[u // 40000000][gid.get(u % 40000000, -(u % 40000000))] += v
def snet(s):
    c = [(n, v) for n, v in per.get(s, {}).items() if n >= 0 and v >= 6]
    return max(c, key=lambda q: q[1])[0] if c else None
wins = []
for t in tiles:
    c = t["core"]
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        X, Y = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if c[0] <= X < c[2] and c[1] <= Y < c[3]: wins.append(dict(x=X, y=Y, x0=int(w["x0"] + t["ox"]), y0=int(w["y0"] + t["oy"]), x1=int(w["x1"] + t["ox"]), y1=int(w["y1"] + t["oy"]), type=w["type"], pad=bool(w.get("pad")), area=w["area"]))
own = {id(w) for w in wins}; wcomp = {}
def comp_at(x, y):
    q = np.asarray(S[max(0, y - 2):y + 3, max(0, x - 2):x + 3]).ravel(); q = q[q > 0]
    return int(np.bincount(q).argmax()) if len(q) else 0
for w in wins: w["c"] = comp_at(int(round(w["x"])), int(round(w["y"]))); wcomp.setdefault(w["c"], w)
def side(w, dx, dy, reach):
    """the strip across the dark frame on one side of the window: (area label, distance) agreed by most rays"""
    x0, y0, x1, y1 = w["x0"], w["y0"], w["x1"], w["y1"]; hits = collections.Counter(); dist = {}
    n = (x1 - x0) if dy else (y1 - y0); ps = range(1, max(2, n - 1), max(1, n // 7))
    for p in ps:
        x, y = (x0 + p, y0 - 1 if dy < 0 else y1) if dy else (x0 - 1 if dx < 0 else x1, y0 + p); dark = 0
        for k in range(reach + 3):
            xx, yy = x + dx * k, y + dy * k
            if not (0 <= xx < W and 0 <= yy < H): break
            v = int(S[yy, xx])
            if v == w["c"]: continue
            if v == 0: dark += 1; continue
            if st[v, 4] < 12: continue
            if dark: hits[v] += 1; dist.setdefault(v, k)
            break
    if not hits: return None
    v, c = hits.most_common(1)[0]
    return (v, dist[v]) if c * 2 >= len(ps) and dist[v] <= reach + 2 else None
cnt = collections.Counter(t[k] for t in T for k in "gsd"); nm = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
def inrom(x, y): return 2440 < x < 7000 and 4690 < y < 6480
C = []; nchk = 0
for w in wins:
    if w["type"] != "contact" or inrom(w["x"], w["y"]): continue
    m = np.asarray(gM[max(0, int(w["y"]) - 2):int(w["y"]) + 3, max(0, int(w["x"]) - 2):int(w["x"]) + 3]).ravel(); m = m[m > 0]
    mn = gid.get(int(np.bincount(m).argmax())) if len(m) else None
    res = []
    for d, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items():
        q = side(w, dx, dy, 9)
        if q is None or field[q[0]] or q[0] in wcomp: continue
        res.append((d, q[0], q[1], snet(q[0])))
    if not res: continue
    nchk += 1
    bad = [r for r in res if r[3] != mn]
    if bad: C.append(dict(x=round(w["x"], 1), y=round(w["y"], 1), w=w["x1"] - w["x0"], h=w["y1"] - w["y0"], metal=mn, sides=[(d, int(s), int(k), n, cnt.get(n, 0)) for d, s, k, n in res], bad=len(bad), ncnt=cnt.get(mn, 0)))
print("contacts checked", nchk, "mismatch", len(C), "with both nets known and used", sum(1 for q in C if q["metal"] is not None and any(s[3] is not None and s[3] != q["metal"] and s[4] for s in q["sides"])))
json.dump(C, open("../out/adj_contacts.json", "w"))
grid = collections.defaultdict(list)
for w in wins: grid[(int(w["x"]) // 16, int(w["y"]) // 16)].append(w)
G = []; ng = nok = 0; why = collections.Counter()
for t in T:
    x, y = t["x"], t["y"]
    if t["tile"] in ("ROM", "RAM", "IR", "CINV", "TREE") or inrom(x, y): continue
    c = [w for a in (-1, 0, 1) for b in (-1, 0, 1) for w in grid[(int(x) // 16 + a, int(y) // 16 + b)]]
    c = [w for w in c if w["x0"] - 3 <= x <= w["x1"] + 3 and w["y0"] - 3 <= y <= w["y1"] + 3]
    if not c: why["no window"] += 1; continue
    w = min(c, key=lambda q: (q["x"] - x) ** 2 + (q["y"] - y) ** 2); ng += 1
    s = {d: side(w, dx, dy, 9) for d, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items()}
    k = {d: (None if q is None else "F" if field[q[0]] else "C" if q[0] in wcomp else "S") for d, q in s.items()}
    n = {d: (snet(s[d][0]) if k[d] == "S" else None) for d in s}
    # contact on the side: its metal
    for d in s:
        if k[d] == "C":
            q = wcomp[s[d][0]]; m = np.asarray(gM[max(0, int(q["y"]) - 2):int(q["y"]) + 3, max(0, int(q["x"]) - 2):int(q["x"]) + 3]).ravel(); m = m[m > 0]; n[d] = gid.get(int(np.bincount(m).argmax())) if len(m) else None
    V = k["u"] in ("S", "C") and k["d"] in ("S", "C"); Hh = k["l"] in ("S", "C") and k["r"] in ("S", "C")
    ax = "ud" if V and not Hh else "lr" if Hh and not V else ("ud" if t["orient"] == "v" else "lr") if V and Hh else None
    if ax is None: why["one side open"] += 1; G.append(dict(id=t["id"], x=x, y=y, type=t["type"], g=t["g"], s=t["s"], d=t["d"], kind=k, nets=n, why="noaxis", w=w["x1"] - w["x0"], h=w["y1"] - w["y0"])); continue
    a, b = n[ax[0]], n[ax[1]]
    if {a, b} == {t["s"], t["d"]}: nok += 1; continue
    why["different nets" if a is not None and b is not None else "strip without a net"] += 1
    G.append(dict(id=t["id"], x=x, y=y, type=t["type"], g=t["g"], s=t["s"], d=t["d"], kind=k, nets=n, axis=ax, why="diff" if a is not None and b is not None else "nonet", w=w["x1"] - w["x0"], h=w["y1"] - w["y0"], strips=[int(s[ax[0]][0]), int(s[ax[1]][0])]))
print("gates checked", ng, "agree", nok, dict(why)); json.dump(G, open("../out/adj_gates.json", "w"))
