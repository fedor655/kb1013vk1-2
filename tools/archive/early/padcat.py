"""padcat.py <work> [out.json] : contacts on dark-cut pads (windows pad=True) judged against the graph
without them. Per pad: the metal side and each diffusion side (driven = has S/D or a name; gates;
names), and what accepting it would do: join two driven nets, rail to rail, gate on own S/D, S==D."""
import sys, os, json
from collections import defaultdict, Counter
import numpy as np
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import egraph
work = sys.argv[1]; outp = sys.argv[2] if len(sys.argv) > 2 else os.path.join(work, "padcat.json")
D = egraph.load(work)
E = D["E"]; rem = D["removed"]; key = D["key"]
tiles = json.load(open(os.path.join(work, "tiles", "tiles.json")))["tiles"]
pads = set()
for t in tiles:
    nl = json.load(open(os.path.join(work, "tiles", t["id"], "netlist.json")))
    c = t["core"]
    for w in nl["windows"]:
        if w.get("pad"):
            x, y = w["cx"] + t["ox"], w["cy"] + t["oy"]
            if c[0] <= x < c[2] and c[1] <= y < c[3]: pads.add((round(x * 2), round(y * 2)))
pe = defaultdict(list)
for i in range(len(E)):
    if rem[i] or int(E[i, 2]) != 0: continue
    k = (round(float(E[i, 3]) * 2), round(float(E[i, 4]) * 2))
    if k in pads: pe[k].append(i)
print("pads", len(pads), "with edges", len(pe), "edges", sum(len(v) for v in pe.values()))
for v in pe.values():
    for i in v: rem[i] = True
comp = egraph.components(D)
drv = defaultdict(bool); gate_of = defaultdict(set); sd_of = defaultdict(set); names = defaultdict(set)
for ti, t in enumerate(D["TR"]):
    if t[4] >= 0: gate_of[int(comp[t[4]])].add(ti)
    for k in (5, 6):
        if t[k] >= 0: drv[int(comp[t[k]])] = True; sd_of[int(comp[t[k]])].add(ti)
for node, nm in D["names"]: drv[int(comp[node])] = True; names[int(comp[node])].add(nm)
TR = D["TR"]
def side(cid):
    return dict(drv=bool(drv[cid]), g=len(gate_of[cid]), sd=len(sd_of[cid]), names=sorted(names[cid]))
rows = []
cat = Counter()
for k, edges in pe.items():
    x, y = k[0] / 2, k[1] / 2
    ends = set()
    mside = None
    for i in edges:
        for n in (int(E[i, 0]), int(E[i, 1])):
            kk = key[n]
            if isinstance(kk, tuple) and len(kk) == 3 and kk[1] == "M": mside = int(comp[n])
            ends.add(int(comp[n]))
    ends = sorted(ends)
    flags = set()
    nd = sum(1 for c in ends if drv[c])
    if nd >= 2: flags.add("two driven")
    if sum(1 for c in ends if names[c]) >= 2 and len(set().union(*[names[c] for c in ends])) >= 2: flags.add("rail-rail")
    for a in ends:
        for b in ends:
            if a != b and (gate_of[a] & sd_of[b]): flags.add("gate on own S/D")
    allsd = defaultdict(set)
    for c in ends:
        for ti in sd_of[c]: allsd[ti].add(c)
    if any(len(v) >= 2 for v in allsd.values()):
        # S and D of one transistor on two different sides
        for ti, v in allsd.items():
            t = TR[ti]
            if t[5] >= 0 and t[6] >= 0 and int(comp[t[5]]) != int(comp[t[6]]) and {int(comp[t[5]]), int(comp[t[6]])} <= set(ends):
                flags.add("S==D")
    m = side(mside) if mside is not None else None
    ds = [side(c) for c in ends if c != mside]
    kind = ("metal driven" if m and m["drv"] else "metal undriven") + " / " + ("diff driven" if any(d["drv"] for d in ds) else "diff undriven")
    cat[kind] += 1
    for f in flags: cat["flag " + f] += 1
    rows.append(dict(x=x, y=y, kind=kind, flags=sorted(flags), metal=m, diff=ds, nends=len(ends)))
json.dump(rows, open(outp, "w"), indent=0)
for k, v in sorted(cat.items()): print(f"{v:5d}  {k}")
