"""segs.py nl : W' (shift register), W (latch) and what each segment pad driver is made of; writes ../out/segs.json by positions"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); G = collections.defaultdict(list); by = collections.defaultdict(list)
for t in T: G[t["g"]].append(t); by[t["s"]].append(t); by[t["d"]].append(t)
rail = lambda n: nm.get(n) in ("VDD", "VSS"); oth = lambda t, n: t["d"] if t["s"] == n else t["s"]
def at(n): return next(((t["type"], t["x"], t["y"], "g") for t in G[n]), None) or next((t["type"], t["x"], t["y"], "s" if t["s"] == n else "d") for t in by[n])
def outs(x):
    r = collections.defaultdict(lambda: {"p": set(), "n": set()})
    for t in G[x]:
        for a in (t["s"], t["d"]):
            b = oth(t, a)
            if rail(a): continue
            if rail(b): r[a][t["type"]].add(None); continue
            if gc[b]: continue
            for u in by[b]:
                if u is not t and u["type"] == t["type"] and rail(oth(u, b)): r[a][t["type"]].add(u["g"])
    return {k: v for k, v in r.items() if v["p"] and v["n"]}
near = lambda x, y: min(T, key=lambda t: (t["x"] - x) ** 2 + (t["y"] - y) ** 2)["g"]; start = {0: (1958, 5534), 1: (1960, 5084.5), 2: (1960.5, 4903.5), 3: (1962, 4596.5)}
C = dict(sh=near(1996, 1) if 0 else None); res = {}
c118 = near(3548, 1105); c127 = near(3558.5, 1082); c101 = near(3779, 1153); c110 = near(3740.5, 1129.5)
for b, (x, y) in start.items():
    q = near(x, y); line = []
    for j in range(8, -1, -1):
        o = outs(q); w1 = [k for k, v in o.items() if gc[k] and (v["p"] & {c101} or (j >= 7 and None not in v["p"] and v["p"] != {c127} and len(v["p"]) == 1))]
        line.append((j, q, o)); nxt = None
        for k, v in o.items():
            if gc[k] < 4 or None in v["p"]: continue
            for z, w in outs(k).items():
                if z != q and None not in w["p"] and gc[z] and not (w["p"] & {c127}) and (w["p"] & {c118} or j == 8):
                    if j < 8 and not v["p"] & {c127}: continue
                    nxt = z
        if nxt is None: break
        q = nxt
    res[b] = line; print("bit", b, "stages", len(line))
    for j, q, o in line: print(f"   W'{j}.{b} net {q} at {at(q)}", {k: (sorted(map(str, v["p"])), sorted(map(str, v["n"])), gc[k], {z: (sorted(map(str, w["p"])), gc[z]) for z, w in outs(k).items()}) for k, v in o.items()})
print("clocks", c118, c127, c101, c110)
json.dump({f"{j}.{b}": at(q) for b, l in res.items() for j, q, o in l}, open("../out/wprime.json", "w"))

WO = {}
for b, l in res.items():
    for j, q, o in l:
        c = [z for k, v in o.items() if None not in v["p"] and not v["p"] & {c127} and gc[k] == 2 for z, w in outs(k).items() if None in w["p"] and gc[z] >= 4]
        WO[f"{j}.{b}"] = at(c[0]) if len(c) == 1 else None
print("W latches found", sum(v is not None for v in WO.values()), "missing", [k for k, v in WO.items() if v is None]); json.dump(WO, open("../out/wout.json", "w"))
