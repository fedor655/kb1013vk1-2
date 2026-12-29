"""pedge.py L x y [L x y ...] : the piece under a point, its box, all its links (also the removed ones) and terminals"""
import sys, json, pickle, numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
D = pickle.load(open("egraph.pkl", "rb")); comp = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
K = egraph.KINDS; a = sys.argv[1:]; tiles = {t["id"]: t for t in json.load(open("tiles/tiles.json"))["tiles"]}
def net(i): return gid.get(int(comp[i]))
for i in range(0, len(a), 3):
    n = egraph.find_node(D, ".", a[i], float(a[i + 1]), float(a[i + 2]))
    if n is None: print(a[i:i + 3], "no piece"); continue
    k = D["key"][n]; t = tiles[k[0]]; z = np.load(f"tiles/{k[0]}/sub.npz")["smreg" if k[1] == "M" else "sreg"]; ys, xs = np.nonzero(z == k[2])
    print(a[i:i + 3], k, "net", net(n), "px", len(xs), "box", (xs.min() + t["ox"], ys.min() + t["oy"], xs.max() + t["ox"], ys.max() + t["oy"]))
    for j in np.nonzero((D["E"][:, 0] == n) | (D["E"][:, 1] == n))[0]:
        e = D["E"][j]; o = int(e[1]) if int(e[0]) == n else int(e[0]); print("    ", K[int(e[2])], (round(float(e[3]), 1), round(float(e[4]), 1)), "->", D["key"][o], "net", net(o), "REMOVED" if D["removed"][j] else "")
    for t_ in D["TR"]:
        for q, nm in ((4, "g"), (5, "s"), (6, "d")):
            if t_[q] == n: print("     terminal", nm, "of", t_[:4], t_[7])
