"""nodeinfo.py <work> L x y [L x y ...] : the egraph piece under each point, its edges (kind, position,
other end + that end's net) and the transistor terminals on it"""
import sys, os, json, pickle
import numpy as np
P = r"D:/kb1013vk1-2/tools"
sys.path.insert(0, P)
import egraph
work = sys.argv[1]; a = sys.argv[2:]
D = egraph.load(work); comp = np.load(os.path.join(work, "egraph_comp.npy"))
gid = {int(k): v for k, v in json.load(open(os.path.join(work, "egraph_gid.json"))).items()}
KINDS = egraph.KINDS
E = D["E"]
for i in range(0, len(a), 3):
    nd = egraph.find_node(D, work, a[i], float(a[i + 1]), float(a[i + 2]))
    if nd is None: print(a[i:i + 3], "-> nothing"); continue
    print(f"{a[i:i+3]} -> {D['key'][nd]} net {gid.get(int(comp[nd]))}")
    for j in np.nonzero((E[:, 0] == nd) | (E[:, 1] == nd))[0]:
        u, v = int(E[j, 0]), int(E[j, 1]); o = v if u == nd else u
        print(f"   {KINDS[int(E[j, 2])]:8s} ({E[j, 3]:.0f},{E[j, 4]:.0f}) {'CUT ' if D['removed'][j] else ''}-> {D['key'][o]} net {gid.get(int(comp[o]))}")
    for t in D["TR"]:
        for k, nm in ((4, "g"), (5, "s"), (6, "d")):
            if t[k] == nd: print(f"   terminal {nm} of {t[2]} at ({t[0]},{t[1]}) {t[7]}")
