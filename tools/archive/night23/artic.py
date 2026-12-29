"""artic.py [min_parts=3] : diffusion / metal pieces whose removal splits a signal net in >= min_parts parts that carry terminals"""
import sys, json, pickle, numpy as np, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools"); sys.setrecursionlimit(1000000)
opt = dict(a.split("=", 1) for a in sys.argv[1:] if "=" in a); MP = int(opt.get("min_parts", 3))
D = pickle.load(open("egraph.pkl", "rb")); comp = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
nl = json.load(open("chip_netlist.json")); nm = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
E = D["E"][~D["removed"]]; key = D["key"]; tiles = {t["id"]: t for t in json.load(open("tiles/tiles.json"))["tiles"]}
adj = collections.defaultdict(set); where = {}
for u, v, k, x, y in E: u, v = int(u), int(v); adj[u].add(v); adj[v].add(u)
# copies of a piece in two tiles (stitch) count as one: union them
par = list(range(len(key)))
def f(x):
    while par[x] != x: par[x] = par[par[x]]; x = par[x]
    return x
for u, v, k, x, y in E:
    if int(k) == 2 and key[int(u)][1] == key[int(v)][1]: par[f(int(u))] = f(int(v))
A = collections.defaultdict(set)
for u in adj:
    for v in adj[u]:
        a, b = f(u), f(v)
        if a != b: A[a].add(b); A[b].add(a)
term = collections.Counter()
for t in D["TR"]:
    for q in (4, 5, 6):
        if t[q] >= 0: term[f(t[q])] += 1
members = collections.defaultdict(list)
for i in range(len(key)): members[f(i)].append(i)
sel = []
for c, ns in ((c, None) for c in A):
    k = key[c]
    n = gid.get(int(comp[c]))
    if n is None or nm.get(n): continue
    if len(A[c]) < MP: continue
    sel.append((c, n))
print("candidates", len(sel)); out = []
for c, n in sel:
    seen = {c}; parts = []
    for s in A[c]:
        if s in seen: continue
        st = [s]; seen.add(s); w = 0
        while st:
            q = st.pop(); w += term[q]
            for v in A[q]:
                if v not in seen: seen.add(v); st.append(v)
        if w: parts.append(w)
    if len(parts) + (1 if term[c] else 0) >= MP: out.append((len(parts), sorted(parts, reverse=True)[:8], term[c], c, n))
out.sort(key=lambda q: (-q[0], -sum(q[1][1:]))); cache = {}
res = []
for np_, parts, own, c, n in out[:int(opt.get("top", 80))]:
    k = next((key[i] for i in members[c] if isinstance(key[i], tuple) and key[i][0] in tiles), key[c])
    if not (isinstance(k, tuple) and k[0] in tiles): print(np_, parts, own, k, n); continue
    t = tiles[k[0]]
    kk = (k[0], k[1])
    if kk not in cache:
        if len(cache) > 6: cache.clear()
        cache[kk] = np.load(f"tiles/{k[0]}/sub.npz")["smreg" if k[1] == "M" else "sreg"]
    ys, xs = np.nonzero(cache[kk] == k[2]); 
    if not len(xs): continue
    j = np.argmin((xs - np.median(xs)) ** 2 + (ys - np.median(ys)) ** 2); b = (int(xs.min() + t["ox"]), int(ys.min() + t["oy"]), int(xs.max() + t["ox"]), int(ys.max() + t["oy"])); fill = len(xs) / ((b[2] - b[0] + 1) * (b[3] - b[1] + 1))
    print(np_, parts, "own", own, k, "net", n, "box", b, "px", len(xs), f"fill {fill:.2f}", "pt", (int(xs[j] + t["ox"]), int(ys[j] + t["oy"]))); res.append(dict(parts=np_, net=n, layer=k[1], box=b, px=len(xs), x=int(xs[j] + t["ox"]), y=int(ys[j] + t["oy"])))
json.dump(res, open("../out/artic.json", "w"))
