"""newmerge.py [old netlist json] : which links of the present graph join nets that were separate in the build the maps gnetM / gnetD belong to"""
import pickle, json, numpy as np, collections, sys
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); tiles = json.load(open("tiles/tiles.json"))["tiles"]; tix = {t["id"]: i for i, t in enumerate(tiles)}
old = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "chip_netlist_t112d.json")); cnt = collections.Counter(t[k] for t in old["transistors"] for k in "gsd")
P = {}
for L in "MD":
    gp, gn = np.load(f"gpiece{L}.npy", mmap_mode="r"), np.load(f"gnet{L}.npy", mmap_mode="r"); H, W = min(gp.shape[0], gn.shape[0]), min(gp.shape[1], gn.shape[1]); d = collections.defaultdict(collections.Counter)
    for y in range(0, H, 512):
        a = np.asarray(gp[y:min(H, y + 512), :W]).ravel().astype(np.int64); b = np.asarray(gn[y:min(H, y + 512), :W]).ravel().astype(np.int64); m = (a > 0) & (b >= 0); u, c = np.unique(a[m] * 100000 + b[m], return_counts=True)
        for q, n in zip(u.tolist(), c.tolist()): d[q // 100000][q % 100000] += n
    for k, v in d.items(): P[(tiles[k // 100000]["id"], L, k % 100000)] = v.most_common(1)[0][0]
on = [P.get(tuple(k)) if isinstance(k, tuple) and len(k) == 3 and k[1] in ("M", "D") else None for k in key]
print("nodes", len(key), "with an old net", sum(v is not None for v in on))
adj = collections.defaultdict(list)
for i in np.nonzero(~rem)[0]: u, v = int(E[i, 0]), int(E[i, 1]); adj[u].append((v, i)); adj[v].append((u, i))
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
res = []; c1 = collections.Counter(); c2 = collections.Counter()
for u, k in enumerate(key):
    if not (isinstance(k, tuple) and k[0] == "STRIP"): continue
    s = collections.defaultdict(list)
    for v, i in adj[u]:
        if on[v] is not None: s[on[v]].append(i)
    big = {n: l for n, l in s.items() if cnt[n] >= 2}
    if len(big) >= 2:
        kinds = {n: sorted({KINDS[int(E[i, 2])] for i in l}) for n, l in big.items()}; res.append((u, k, big, kinds)); c1["contact" if any("contact" in q for q in kinds.values()) else "strip"] += 1
for i in np.nonzero(~rem)[0]:
    u, v = int(E[i, 0]), int(E[i, 1]); a, b = on[u], on[v]
    if a is not None and b is not None and a != b and cnt[a] >= 2 and cnt[b] >= 2: c2[KINDS[int(E[i, 2])]] += 1
print("STRIP nodes that join old nets:", len(res), dict(c1)); print("direct links between old nets:", dict(c2))
st = [np.load("strips_info.npz")["st"], np.load("strips_hi_info.npz")["st"]]
json.dump([dict(strip=list(k), box=[int(z) for z in st[k[1]][k[2]]], nets={int(n): [[KINDS[int(E[i, 2])], float(E[i, 3]), float(E[i, 4])] for i in l] for n, l in big.items()}) for u, k, big, kinds in res], open("../out/newmerge.json", "w"))
for u, k, big, kinds in res[:25]: print(k, st[k[1]][k[2]].tolist(), {n: (cnt[n], [(KINDS[int(E[i, 2])], int(E[i, 3]), int(E[i, 4])) for i in l][:2]) for n, l in big.items()})
