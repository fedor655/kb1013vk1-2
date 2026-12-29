"""g2.py nl.json : second, independent transistor search on the no-metal photo.
Every small closed bright area (maps at two brightness thresholds) with a bright core, a dark frame and strips on two opposite sides is a gate window.
-> out/g2.json: all windows found, with the nets of the strips / metal and the nearest device of the netlist"""
import sys, json, numpy as np, collections, cv2
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
gD = np.load("gcompD.npy", mmap_mode="r"); gM = np.load("gcompM.npy", mmap_mode="r"); H, W = gD.shape; nm = np.load("full/nm.npy", mmap_mode="r")
LAB = np.empty((H, W, 3), np.uint8)
for y in range(0, H, 1024): LAB[y:y + 1024] = cv2.cvtColor(np.ascontiguousarray(nm[y:min(H, y + 1024), :W]), cv2.COLOR_BGR2LAB)
from scipy.spatial import cKDTree
kt = cKDTree([(t["x"], t["y"]) for t in T])
def metal(x, y, r=2):
    m = np.asarray(gM[max(0, y - r):y + r + 1, max(0, x - r):x + r + 1]).ravel(); m = m[m > 0]
    return gid.get(int(np.bincount(m).argmax()), -1) if len(m) else None
found = []
for name in ("strips", "strips_hi"):
    S = np.load(name + ".npy")[:H, :W]; Z = np.load(name + "_info.npz"); st, A, B, Lm = Z["st"], Z["A"], Z["B"], Z["L"]
    field = (A > 130) | ((st[:, 4] > 10000) & (A > 124)); field[0] = True
    per = collections.defaultdict(collections.Counter)
    for y in range(0, H, 256):
        a = S[y:y + 256]; b = np.asarray(gD[y:y + 256]); m = (a > 0) & (b > 0); k, c = np.unique(a[m].astype(np.int64) * 40000000 + b[m], return_counts=True)
        for u, v in zip(k.tolist(), c.tolist()): per[u // 40000000][gid.get(u % 40000000, -1)] += v
    def snet(s):
        c = [(n, v) for n, v in per.get(s, {}).items() if v >= 6]
        c1 = [q for q in c if q[0] >= 0]
        return max(c1, key=lambda q: q[1])[0] if c1 else (-1 if c else None)
    small = []; core = {}
    for v in range(1, len(st)):
        x0, y0, w, h, a = (int(q) for q in st[v])
        if a < 4 or a > 700 or max(w, h) > 60 or min(w, h) > 16 or x0 < 3 or y0 < 3 or x0 + w > W - 3 or y0 + h > H - 3: continue
        p = LAB[y0:y0 + h, x0:x0 + w][S[y0:y0 + h, x0:x0 + w] == v].astype(np.int16); l80 = float(np.percentile(p[:, 0], 80))
        if l80 < 158: continue
        t = p[p[:, 0] >= np.percentile(p[:, 0], 60)]; core[v] = (l80, float(np.median(t[:, 1])), float(np.median(t[:, 2]))); small.append(v)
    small_set = set(small)
    def side(v, dx, dy, reach):
        x0, y0, w, h, _ = (int(q) for q in st[v]); x1, y1 = x0 + w, y0 + h; hits = collections.Counter(); dist = {}
        n = w if dy else h; ps = list(range(1, max(2, n - 1), max(1, n // 7)))
        for p in ps:
            x, y = (x0 + p, y0 - 1 if dy < 0 else y1) if dy else (x0 - 1 if dx < 0 else x1, y0 + p); dark = 0
            for k in range(reach + 3):
                xx, yy = x + dx * k, y + dy * k
                if not (0 <= xx < W and 0 <= yy < H): break
                u = int(S[yy, xx])
                if u == v: continue
                if u == 0: dark += 1; continue
                if st[u, 4] < 12: continue
                if dark: hits[u] += 1; dist.setdefault(u, k)
                break
        if not hits: return None
        u, c = hits.most_common(1)[0]
        return (u, dist[u]) if c * 2 >= len(ps) and dist[u] <= reach + 2 else None
    n0 = len(found)
    for v in small:
        x0, y0, w, h, a = (int(q) for q in st[v]); x, y = x0 + w / 2 - .5, y0 + h / 2 - .5
        s = {k: side(v, dx, dy, 9 if name == "strips" else 11) for k, (dx, dy) in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items()}
        ok = {k: (q is not None and not field[q[0]] and q[0] not in small_set) for k, q in s.items()}
        for ax in ("ud", "lr"):
            if not (ok[ax[0]] and ok[ax[1]]): continue
            p, r = s[ax[0]][0], s[ax[1]][0]
            if p == r: continue
            o = "lr" if ax == "ud" else "ud"; d, i = kt.query((x, y))
            found.append(dict(x=x, y=y, w=w, h=h, area=a, ax=ax, other=int(ok[o[0]]) + int(ok[o[1]]), nets=[snet(p), snet(r)], sB=[float(B[p]), float(B[r])], sA=[float(A[p]), float(A[r])], metal=metal(int(x), int(y)), L=core[v][0], A=core[v][1], B=core[v][2], map=name, d=round(float(d), 1), dev=T[int(i)]["id"], pts=[[x0 + w // 2 if ax == "ud" else x0 - 1 - s["l"][1] - 1, y0 - 1 - s["u"][1] - 1 if ax == "ud" else y0 + h // 2], [x0 + w // 2 if ax == "ud" else x0 + w + s["r"][1] + 1, y0 + h + s["d"][1] + 1 if ax == "ud" else y0 + h // 2]]))
    print(name, "small bright areas", len(small), "gate-like", len(found) - n0); del S
# merge the two maps
found.sort(key=lambda q: (q["map"] != "strips", q["other"])); keep = []; kk = {}
for q in found:
    g = (int(q["x"]) // 8, int(q["y"]) // 8); dup = False
    for a in (-1, 0, 1):
        for b in (-1, 0, 1):
            for r in kk.get((g[0] + a, g[1] + b), []):
                if r["ax"] == q["ax"] and abs(r["x"] - q["x"]) < 6 and abs(r["y"] - q["y"]) < 6: dup = True
    if not dup: keep.append(q); kk.setdefault(g, []).append(q)
json.dump(keep, open("../out/g2.json", "w")); print("windows found", len(keep), "with a device within 6 px", sum(q["d"] < 6 for q in keep))
