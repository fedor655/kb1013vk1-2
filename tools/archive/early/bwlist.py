"""bwlist.py <work> : the bigwin (big contact opening) links of the last build, by bar: accepted / rejected"""
import sys, os, pickle, collections, json
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
from egraph import KINDS, components
work = sys.argv[1]
D = pickle.load(open(os.path.join(work, "egraph.pkl"), "rb"))
E, rem, key = D["E"], D["removed"], D["key"]
BW = KINDS.index("bigwin")
comp = components(D)
gid = json.load(open(os.path.join(work, "egraph_gid.json")))
net = lambda n: gid.get(str(int(comp[n])))
bars = collections.defaultdict(list)
for i in np.nonzero(E[:, 2] == BW)[0]:
    u, v = int(E[i, 0]), int(E[i, 1])
    bars[u].append((i, v))
probs = {}
for p in D["problems"]:
    if p.startswith("info: big contact opening"):
        xy = p.split("(")[1].split(")")[0]; probs.setdefault(xy, p[len("info: big contact opening "):])
rows = []
for u, lst in bars.items():
    i0 = lst[0][0]
    acc = [not rem[i] for i, _ in lst]
    mnet = net(lst[0][1])
    rows.append((E[i0, 4] // 50, E[i0, 3], u, lst, acc, mnet))
rows.sort()
nm = {int(k): v["name"] for k, v in json.load(open(os.path.join(work, "chip_netlist.json")))["nets"].items() if v.get("name")}
for _, x, u, lst, acc, mnet in rows:
    i0 = lst[0][0]
    tag = "ACC" if acc[0] else "rej"
    print(f"{tag} bar {key[u]} at ({E[i0, 3]:.0f},{E[i0, 4]:.0f}) metal net {mnet}({nm.get(mnet, '')}) "
          f"pieces {sum(acc[1:])}/{len(acc) - 1} accepted; {probs.get(f'{E[i0, 3]:.0f},{E[i0, 4]:.0f}', '')}")
    for (i, v), a in zip(lst[1:], acc[1:]):
        print(f"      {'+' if a else '-'} {key[v]} at ({E[i, 3]:.0f},{E[i, 4]:.0f}) -> net {net(v)}")
