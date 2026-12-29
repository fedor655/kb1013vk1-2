"""chain4.py nl : follows the four shift chains of the display from stage 8 to stage 0 through the clocked inverters; prints nets, positions, clocks; writes ../out/shift.json"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); G = collections.defaultdict(list); by = collections.defaultdict(list)
for t in T: G[t["g"]].append(t); by[t["s"]].append(t); by[t["d"]].append(t)
rail = lambda n: nm.get(n) in ("VDD", "VSS"); oth = lambda t, n: t["d"] if t["s"] == n else t["s"]
def outs(x):                                   # nets driven by a (clocked) inverter whose input is x: {net: (p clocks, n clocks, position)}
    r = collections.defaultdict(lambda: {"p": set(), "n": set(), "at": None})
    for t in G[x]:
        for a in (t["s"], t["d"]):
            b = oth(t, a)
            if rail(a): continue
            if rail(b): r[a][t["type"]].add(None); r[a]["at"] = r[a]["at"] or (t["x"], t["y"]); continue
            if gc[b]: continue
            for u in by[b]:
                if u is not t and u["type"] == t["type"] and rail(oth(u, b)): r[a][t["type"]].add(u["g"]); r[a]["at"] = r[a]["at"] or (t["x"], t["y"])
    return {k: v for k, v in r.items() if v["p"] and v["n"] and gc[k]}
seed = {0: (1960, 5534), 1: (1960, 5084.5), 2: (1960.5, 4903.5), 3: (1962, 4596.5)}; out = {}
for b, (x, y) in seed.items():
    q = min(T, key=lambda t: (t["x"] - x) ** 2 + (t["y"] - y) ** 2)["g"]; line = []
    for j in range(8, -1, -1):
        o = outs(q); line.append(dict(stage=j, q=q)); y_ = [(k, v) for k, v in o.items() if gc[k] >= 4]
        nx = []
        for k, v in y_:
            for z, w in outs(k).items():
                if z != q and None not in w["p"]: nx.append((k, z, v, w))
        nx = [z for z in nx if None not in z[2]["p"]]
        if not nx: line[-1]["end"] = {k: (sorted(v["p"], key=str), sorted(v["n"], key=str), v["at"]) for k, v in o.items()}; break
        if len(nx) > 1: line[-1]["many"] = [(k, z) for k, z, _, _ in nx]
        k, z, v, w = nx[0]; line[-1].update(m=k, at=v["at"], load=(sorted(v["p"]), sorted(v["n"])), out=(sorted(w["p"]), sorted(w["n"]))); q = z
    out[b] = line; print("bit", b)
    for l in line: print("   ", l)
json.dump(out, open("../out/shift.json", "w"), default=list)
