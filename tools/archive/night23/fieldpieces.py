"""fieldpieces.py : diffusion pieces that lie in the field (violet, one huge open area on the no-metal photo) and still link things"""
import sys, json, pickle, numpy as np, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
D = pickle.load(open("egraph.pkl", "rb")); comp = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
nl = json.load(open("chip_netlist.json")); nm = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
tiles = json.load(open("tiles/tiles.json"))["tiles"]; z = np.load("strips_info.npz"); st, A = z["st"], z["A"]; S = np.load("strips.npy", mmap_mode="r"); E = D["E"]; rem = D["removed"]; key = D["key"]
idx = {k: i for i, k in enumerate(key)}; deg = collections.defaultdict(list); term = collections.defaultdict(list)
for j, (u, v, k, x, y) in enumerate(E):
    if rem[j] or int(k) == 2: continue
    deg[int(u)].append((int(k), round(x), round(y), int(v))); deg[int(v)].append((int(k), round(x), round(y), int(u)))
for t in D["TR"]:
    for q in (5, 6):
        if t[q] >= 0: term[t[q]].append((t[0], t[1], t[2]))
field = (A > 130) & (st[:, 4] > 10000); field[0] = False; out = []
for t in tiles:
    L_ = egraph.load_sub(".", t["id"]); c, ox, oy = t["core"], t["ox"], t["oy"]; x1, y1 = min(c[2], S.shape[1]), min(c[3], S.shape[0])
    P = L_["sreg"][c[1] - oy:y1 - oy, c[0] - ox:x1 - ox]; s = np.asarray(S[c[1]:y1, c[0]:x1]); m = (P > 0) & (s > 0)
    n = np.bincount(P[m], minlength=int(P.max()) + 1); f = np.bincount(P[m & field[s]], minlength=len(n)); a = np.bincount(P.ravel(), minlength=len(n))
    for p in np.nonzero((n > 25) & (f > .6 * n))[0]:
        i = idx.get((t["id"], "D", int(p)))
        if i is None: continue
        q = [e for e in deg[i]]; con = {e[3] for e in q if e[0] in (0, 8, 9)}; net = gid.get(int(comp[i]))
        if len(q) + len(term[i]) < 2: continue
        ys, xs = np.nonzero(P == p); b = (int(xs.min() + c[0]), int(ys.min() + c[1]), int(xs.max() + c[0]), int(ys.max() + c[1])); j = np.argmin((xs - np.median(xs)) ** 2 + (ys - np.median(ys)) ** 2)
        out.append((len(con), len(q), len(term[i]), int(a[p]), b, (int(xs[j] + c[0]), int(ys[j] + c[1])), net, nm.get(net), t["id"], int(p)))
out.sort(reverse=True); print(len(out))
for o in out[:120]: print(o)
json.dump(out, open("../out/fieldpieces.json", "w"))
