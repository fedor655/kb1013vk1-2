"""padmap.py nl : which stage and bit of the display registers each segment pad belongs to -> ../out/padmap.json (positions, so it holds for every build)"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); by = collections.defaultdict(list)
for t in T: by[t["s"]].append(t); by[t["d"]].append(t)
W1 = json.load(open("../out/wprime.json")); near = lambda ty, x, y: min((t for t in T if t["type"] == ty), key=lambda t: (t["x"] - x) ** 2 + (t["y"] - y) ** 2)
Q = {near(ty, x, y)[k]: s for s, (ty, x, y, k) in W1.items()}; assert len(Q) == 36
rail = lambda n: nm.get(n) in ("VDD", "VSS")
def inputs(n):                                 # gate nets of everything that drives n (through nodes without gates)
    r, st, seen = set(), [n], {n}
    while st:
        m = st.pop()
        for t in by[m]:
            r.add(t["g"]); o = t["d"] if t["s"] == m else t["s"]
            if not rail(o) and not gc[o] and o not in seen: seen.add(o); st.append(o)
    return r
out = {}
for t in T:
    if t["type"] == "p" and t.get("wl") and 130 <= t["wl"][0] <= 160 and nm.get(t["g"]) != "VSS" and t.get("tile") not in ("ROM", "ROMT", "RAM"):
        lev = {t["g"]}; hit = set(); seen = set(); d = 0
        while not hit and d < 5:
            lev = {i for n in lev for i in inputs(n) if not rail(i)} - seen; seen |= lev; hit = {Q[i] for i in lev if i in Q}; d += 1
        o = [n for n in (t["s"], t["d"]) if nm.get(n) != "VDD"]; n = [u for u in T if u["type"] == "n" and u["g"] == t["g"]]; pad = [x for x in (t["s"], t["d"]) if any(x in (u["s"], u["d"]) for u in n)]
        out[f"{t['x']},{t['y']}"] = (sorted(hit), d, (n[0]["x"], n[0]["y"]), pad); print((t["x"], t["y"]), "->", sorted(hit), "after", d, "gates; pad net", pad)
S = [v[0][0] for v in out.values() if len(v[0]) == 1]; print("pads", len(out), "with one register bit", len(S), "different", len(set(S)), "missing", sorted(set(W1) - set(S)))
json.dump({v[0][0]: (k, v[2]) for k, v in out.items() if len(v[0]) == 1}, open("../out/padmap.json", "w"))
