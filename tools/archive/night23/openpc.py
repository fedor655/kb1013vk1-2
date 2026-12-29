"""openpc.py : never-closed pieces that carry links or terminals in the current build -> out/openpc.json"""
import numpy as np, json, pickle, collections, cv2
cl = pickle.load(open("closedT.pkl", "rb")); D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
C = np.load("egraph_comp.npy"); gid = {int(k): x for k, x in json.load(open("egraph_gid.json")).items()}
adj = collections.defaultdict(list)
for j in np.nonzero(~rem)[0]: adj[int(E[j, 0])].append(j); adj[int(E[j, 1])].append(j)
term = collections.defaultdict(list)
for t in D["TR"]:
    for q in (5, 6):
        if t[q] >= 0: term[t[q]].append((t[2], round(t[0], 1), round(t[1], 1), "sd"[q - 5]))
gp = np.load("gpieceD.npy", mmap_mode="r"); nm = np.load("full/nm.npy", mmap_mode="r"); H, W = min(gp.shape[0], nm.shape[0]), min(gp.shape[1], nm.shape[1])
tiles = json.load(open("tiles/tiles.json"))["tiles"]; ti = {t["id"]: j for j, t in enumerate(tiles)}; from scipy import ndimage as ndi
want = collections.defaultdict(list)
for j, k in enumerate(key):
    if len(k) == 3 and k[1] == "D" and k in cl and cl[k][0] == 0 and (adj[j] or term[j]): want[k[0]].append((k, j))
out = []
for t in tiles:
    if not want[t["id"]]: continue
    c = t["core"]; a = np.asarray(gp[c[1]:min(H, c[3]), c[0]:min(W, c[2])]); a = np.where(a > 0, a - ti[t["id"]] * 100000, 0); ob = ndi.find_objects(a)
    for k, j in want[t["id"]]:
        if k[2] > len(ob) or ob[k[2] - 1] is None: continue
        s = ob[k[2] - 1]; m = a[s] == k[2]; ys, xs = np.nonzero(m); mm = len(ys) // 2; x0, y0 = s[1].start + c[0], s[0].start + c[1]
        q = cv2.cvtColor(np.ascontiguousarray(nm[y0:y0 + m.shape[0], x0:x0 + m.shape[1]]), cv2.COLOR_BGR2LAB)[m]; th = float(cv2.distanceTransform(np.pad(m, 1).astype(np.uint8), cv2.DIST_L2, 3).max() * 2)
        out.append(dict(key=list(k), x=float(xs[mm] + x0), y=float(ys[mm] + y0), px=int(m.sum()), box=[x0, y0, x0 + m.shape[1] - 1, y0 + m.shape[0] - 1], lab=np.median(q, 0).astype(int).tolist(), th=round(th, 1), viol=round(float((q[:, 1] >= 128).mean()), 2), net=gid.get(int(C[j])), links=[[KINDS[int(E[e, 2])], float(E[e, 3]), float(E[e, 4])] for e in adj[j]], term=term[j]))
json.dump(out, open("../out/openpc.json", "w")); print("open pieces with links or terminals:", len(out), "with net:", sum(o["net"] is not None for o in out), "terminals:", sum(bool(o["term"]) for o in out)); print(collections.Counter(l[0] for o in out for l in o["links"]))
print("px", np.percentile([o["px"] for o in out], [0, 10, 25, 50, 75, 90, 100])); print("th", np.percentile([o["th"] for o in out], [0, 10, 25, 50, 75, 90, 100]))
