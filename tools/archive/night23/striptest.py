import sys, os, json, numpy as np, collections, pickle
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph, strips
work = "."; tiles = json.load(open("tiles/tiles.json"))["tiles"]; nl = json.load(open(sys.argv[1]))
wins = []; con = []
for t in tiles:
    c = t["core"]
    for w in json.load(open(f"tiles/{t['id']}/netlist.json"))["windows"]:
        x, y = w["cx"] + t["ox"], w["cy"] + t["oy"]
        if c[0] <= x < c[2] and c[1] <= y < c[3]: wins.append((x, y)); con.append(w["type"])
wins += [(q["x"], q["y"]) for q in nl["transistors"]]
cache = {}
def labels(t):
    cache.clear(); cache[t["id"]] = egraph.load_sub(work, t["id"]); return cache[t["id"]]
out, span = strips.links(work, tiles, labels, wins)
D = pickle.load(open("egraph.pkl", "rb")); comp = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
idx = {k: i for i, k in enumerate(D["key"])}
def net(k): return gid.get(int(comp[idx[k]])) if k in idx else None
cnt = collections.Counter(t[k] for t in nl["transistors"] for k in "gsd")
same = diff = none = 0; L = []
for a, b, x, y in out:
    na, nb = net(a), net(b)
    if na is not None and na == nb: same += 1
    elif na is None or nb is None: none += 1
    else: diff += 1; L.append((na, nb, cnt[na], cnt[nb], x, y))
print("links", len(out), "same net", same, "one side without a net", none, "different nets", diff, "both with devices", sum(1 for q in L if q[2] and q[3])); print("pieces that span two strips", len(span))
json.dump(L, open("../out/striplinks_diff.json", "w")); json.dump([[list(map(str, a)), [(int(s), int(w)) for s, w in v], x, y, net(a), cnt[net(a)]] for a, v, x, y in span], open("../out/stripspan.json", "w"))
nm = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
par = {}
def f(x):
    while par.get(x, x) != x: x = par[x]
    return x
for na, nb, *_ in L:
    a, b = f(na), f(nb)
    if a != b: par[b] = a
g = collections.defaultdict(set)
for n in set([q[0] for q in L] + [q[1] for q in L]): g[f(n)].add(n)
for r, v in g.items():
    names = {nm[n] for n in v if n in nm}
    if len(names) > 1 or len(v) > 6: print("group", len(v), names, sorted(v)[:20])
