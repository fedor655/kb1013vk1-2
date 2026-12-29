"""pairs.py : from devchk.json: strip next to a window whose net differs from the device's terminal on that side -> candidate missing joins (out/pairs.json)"""
import json, collections, numpy as np, pickle
nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; cnt = collections.Counter(t[k] for t in T for k in "gsd"); O = json.load(open("../out/devchk.json")); HUB = {90, 94, 95, 96, 97, 98, 99, 100, 101, 102, 103}
TR = pickle.load(open("egraph.pkl", "rb")); key = TR["key"]; tr = {(round(t[0], 1), round(t[1], 1), t[2]): t for t in TR["TR"]}
out = []
for r in O:
    if r["why"] not in ("diff", "nonet"): continue
    a = "ud" if r["o"] == "v" else "lr"
    if r["why"] == "axis": continue
    t = tr.get((round(r["x"], 1), round(r["y"], 1), r["type"]))
    for side, term, q in ((a[0], "s", 5), (a[1], "d", 6)):
        s = r["sides"][side]
        if not s or s["c"] == "F": out.append(dict(x=r["x"], y=r["y"], side=side, dev=r[term], strip=None, c=s["c"] if s else "-", type=r["type"], key=str(key[t[q]]) if t and t[q] >= 0 else None)); continue
        if s["net"] == r[term]: continue
        out.append(dict(x=r["x"], y=r["y"], side=side, dev=r[term], strip=s["net"], c=s["c"], area=s["area"], k=s["k"], v=s["v"], type=r["type"], key=str(key[t[q]]) if t and t[q] >= 0 else None, other=r["nets"]))
a = [o for o in out if o["strip"] is not None and o["c"] == "S" and o["strip"] not in HUB]
print("sides that differ", len(out), "with a strip of another net", len(a), "of them supply on the device side", sum(o["dev"] in HUB for o in a))
g = collections.defaultdict(list)
for o in a: g[(o["dev"], o["strip"])].append(o)
for k, v in sorted(g.items(), key=lambda z: (z[1][0]["y"] // 300, z[1][0]["x"])): print(f"dev {k[0]} ({cnt[k[0]]}) strip {k[1]} ({cnt[k[1]]}) x{len(v)}:", " ".join(f"({o['x']:.0f},{o['y']:.0f}){o['side']}/{o['k']}/{o['area']}" for o in v[:4]))
json.dump(out, open("../out/pairs.json", "w"))
