"""links.py x0 y0 x1 y1 [net] : all accepted links (kind, pieces) with an end inside the box; and with net=: every M piece of the net near the box"""
import sys, pickle, json, numpy as np, collections
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], D["E"], D["removed"]
KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
gM = np.load("gcompM.npy", mmap_mode="r"); gD = np.load("gcompD.npy", mmap_mode="r"); C = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
x0, y0, x1, y1 = (int(float(v)) for v in sys.argv[1:5])
print("nets here: M", {gid.get(int(c)): int(n) for c, n in zip(*np.unique(gM[y0:y1, x0:x1], return_counts=True)) if c > 0}, "D", {gid.get(int(c)): int(n) for c, n in zip(*np.unique(gD[y0:y1, x0:x1], return_counts=True)) if c > 0})
E = np.asarray(E); print("E", E.shape, E.dtype, E[:2])
xy = E[:, 3:5] if E.shape[1] > 4 else None
for i, e in enumerate(E):
    X, Y = e[3], e[4]
    if x0 <= X < x1 and y0 <= Y < y1:
        u, v, kd = int(e[0]), int(e[1]), int(e[2])
        print(KINDS[kd], "CUT" if rem[i] else "", (round(float(X)), round(float(Y))), key[u], gid.get(int(C[u])), "-", key[v], gid.get(int(C[v])))
