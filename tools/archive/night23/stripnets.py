"""stripnets.py nl.json : strips (closed bright areas of the no-metal photo) that carry two or more diffusion nets, or none"""
import sys, numpy as np, json, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]
gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}
z = np.load("strips_info.npz"); st, L, A, B = z["st"], z["L"], z["A"], z["B"]; lab = np.load("strips.npy", mmap_mode="r"); gD = np.load("gcompD.npy", mmap_mode="r")
H, W = min(lab.shape[0], gD.shape[0]), min(lab.shape[1], gD.shape[1]); n = len(st)
field = (A > 130) | (st[:, 4] > 200000); print("field-like comps", int(field.sum()))
acc = collections.Counter()
for y in range(0, H, 256):
    y1 = min(H, y + 256); a = np.asarray(lab[y:y1, :W]); b = np.asarray(gD[y:y1, :W]); m = (a > 0) & (b > 0)
    k, c = np.unique(a[m].astype(np.int64) * 40000000 + b[m], return_counts=True)
    for u, v in zip(k.tolist(), c.tolist()): acc[u] += v
per = collections.defaultdict(collections.Counter)
for u, v in acc.items():
    s, d = divmod(u, 40000000); per[s][gid.get(d, -d)] += v
cnt = collections.Counter(t[k] for t in T for k in "gsd"); sd = collections.Counter(t[k] for t in T for k in "sd")
two = []
for s, c in per.items():
    if field[s] or st[s, 4] < 24: continue
    big = [(k, v) for k, v in c.items() if v >= 8]
    if len(big) >= 2: two.append((s, big))
print("strips with nets:", len(per), " with two or more nets:", len(two))
def real(k): return k >= 0 and cnt.get(k, 0) > 0
two2 = [(s, [q for q in b if real(q[0])]) for s, b in two]; two2 = [q for q in two2 if len(q[1]) >= 2]
print("both nets carry devices:", len(two2))
out = []
for s, b in two2:
    x, y, w, h, ar = st[s].tolist(); out.append(dict(s=int(s), x=x, y=y, w=w, h=h, area=ar, A=round(float(A[s]), 1), B=round(float(B[s]), 1), L=round(float(L[s]), 1), nets=[(int(k), int(v), sd.get(k, 0), cnt.get(k, 0)) for k, v in sorted(b, key=lambda q: -q[1])]))
json.dump(out, open("../out/stripnets.json", "w"))
print("area hist", np.histogram([o["area"] for o in out], bins=[0, 50, 100, 200, 500, 1000, 5000, 50000, 1e9])[0]); print("A hist", np.histogram([o["A"] for o in out], bins=[80, 100, 105, 110, 115, 120, 125, 130])[0])
rom = [o for o in out if 2440 < o["x"] < 7000 and 4690 < o["y"] < 6480]; print("inside the ROM", len(rom))
