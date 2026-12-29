"""decchain.py <netlist> [bus=3574] [box=2380,3300,7200,4760] [json=out.json]: the product terms of the decoder matrix.
Bus --(enable keys, rows 20..22)--> group node --(series keys of one column)--> column top (= decoder output).
For every group node every column is walked up through p keys inside the box (a node with several continuing keys
branches); printed per column: the top node, the keys' gate nets by row index (row = round((y - 4205) / 22.75)) and
where the top goes (its gates / S/D outside the chain)."""
import sys, json, collections
import numpy as np
a = sys.argv[1:]
opt = dict(x.split("=", 1) for x in a[1:] if "=" in x)
nl = json.load(open(a[0])); T = nl["transistors"]
names = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
bus = int(opt.get("bus", 3574))
x0, y0, x1, y1 = [float(v) for v in opt.get("box", "2380,3300,7200,4760").split(",")]
inb = [i for i, t in enumerate(T) if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1 and t["type"] == "p"]
bynet = collections.defaultdict(list)
for i in inb:
    t = T[i]; bynet[t["s"]].append(i); bynet[t["d"]].append(i)
allsd = collections.defaultdict(list); allg = collections.defaultdict(list)
for i, t in enumerate(T):
    allsd[t["s"]].append(i); allsd[t["d"]].append(i); allg[t["g"]].append(i)
def row(y): return int(round((y - 4205) / 22.75))
def other(j, n): return T[j]["d"] if T[j]["s"] == n else T[j]["s"]
groups = collections.defaultdict(list)            # group node -> enable keys
for i in bynet[bus]: groups[other(i, bus)].append(i)
cols = []
stop = {bus} | set(groups)
def walk(node, path, seen, grp, ylast):
    nxt = [j for j in bynet[node] if j not in path and T[j]["y"] < ylast - 2 and other(j, node) not in stop
           and other(j, node) not in seen]
    if not nxt or len(cols) > 5000:
        cols.append((grp, node, path)); return
    for j in nxt:
        walk(other(j, node), path + [j], seen | {node}, grp, T[j]["y"])
for g, en in groups.items():
    if g == bus: continue
    for j in bynet[g]:
        if j in en or other(j, g) in stop: continue
        walk(other(j, g), [j], {g}, g, T[j]["y"])
res = []
for g, top, path in cols:
    xs = [T[j]["x"] for j in path]
    gates = sorted((row(T[j]["y"]), T[j]["g"]) for j in path)
    en = sorted({T[i]["g"] for i in groups[g]})
    res.append(dict(x=float(np.median(xs)), group=g, enable=en, top=top, rows=[[r, gt] for r, gt in gates],
                    topg=len(allg[top]), topsd=len(allsd[top]) - 1, ymin=min(T[j]["y"] for j in path)))
res.sort(key=lambda r: r["x"])
for r in res:
    print(f"x {r['x']:6.0f} en {','.join(map(str, r['enable']))} grp {r['group']}: "
          + " ".join(f"r{q}:{gt}" for q, gt in r["rows"]) + f"  | top {r['top']}{'(' + names[r['top']] + ')' if r['top'] in names else ''}"
          f" {r['topg']} g {r['topsd']} sd, top key y {r['ymin']:.0f}")
print(f"{len(groups)} group nodes, {len(res)} columns")
if "json" in opt: json.dump(res, open(opt["json"], "w")); print("->", opt["json"])
