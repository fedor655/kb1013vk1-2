"""slivers.py <tools> <work> [maxarea]: all diffusion slivers between two contacts (no terminals, 2 contact links to different metal)"""
import sys, os, json
sys.path.insert(0, sys.argv[1])
import numpy as np
from collections import defaultdict, Counter
import egraph as eg
work = sys.argv[2]; maxa = int(sys.argv[3]) if len(sys.argv) > 3 else 100
D = eg.load(work); tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
ar = eg.piece_areas(work, tiles); w = eg.terminal_weights(D)
comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
E = D["E"]; key = D["key"]
inc = defaultdict(list)
for i in range(len(E)):
    if not D["removed"][i]:
        inc[int(E[i, 0])].append(i); inc[int(E[i, 1])].append(i)
out = []
for n, kk in enumerate(key):
    if not (isinstance(kk, tuple) and len(kk) == 3 and kk[1] == "D"): continue
    a_ = ar.get(kk, 10 ** 9)
    if a_ > maxa or w[n] != [0, 0, 0] or len(inc[n]) != 2: continue
    a, b = inc[n]
    if eg.KINDS[int(E[a, 2])] != "contact" or eg.KINDS[int(E[b, 2])] != "contact": continue
    ma = int(E[a, 0]) if int(E[a, 1]) == n else int(E[a, 1]); mb = int(E[b, 0]) if int(E[b, 1]) == n else int(E[b, 1])
    if ma == mb: continue
    d = float(np.hypot(E[a, 3] - E[b, 3], E[a, 4] - E[b, 4]))
    out.append((kk, a_, (round(float(E[a, 3])), round(float(E[a, 4]))), (round(float(E[b, 3])), round(float(E[b, 4]))), round(d), key[ma], key[mb], gid.get(int(comp[n]))))
print("slivers:", len(out), "area hist:", Counter(min(o[1] // 10 * 10, 100) for o in out), "dist hist:", Counter(min(o[4] // 5 * 5, 60) for o in out))
for o in out: print(" ", o)
