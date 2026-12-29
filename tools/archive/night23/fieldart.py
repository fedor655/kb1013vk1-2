"""fieldart.py : of the pieces of fieldpieces.json, those whose removal splits their net in parts that carry terminals"""
import sys, json, pickle, numpy as np, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
D = pickle.load(open("egraph.pkl", "rb")); E = D["E"][~D["removed"]]; key = D["key"]; idx = {k: i for i, k in enumerate(key)}
F = json.load(open("../out/fieldpieces.json")); nl = json.load(open("chip_netlist.json")); nm = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
adj = collections.defaultdict(set)
for u, v, k, x, y in E: adj[int(u)].add(int(v)); adj[int(v)].add(int(u))
term = collections.Counter()
for t in D["TR"]:
    for q in (4, 5, 6):
        if t[q] >= 0: term[t[q]] += 1
named = {n for n, _ in D["names"]}
isf = {idx[(o[8], "D", o[9])] for o in F}
# a field piece and its field copies in the neighbour tiles go together
out = []
for o in F:
    i = idx[(o[8], "D", o[9])]; grp = {i}; st = [i]
    while st:
        q = st.pop()
        for v in adj[q]:
            if v not in grp and key[v][1] == "D" and v in isf: grp.add(v); st.append(v)
    seen = set(grp); parts = []
    for s in {v for q in grp for v in adj[q]} - grp:
        if s in seen: continue
        st = [s]; seen.add(s); w = 0; c = 0; nmd = False
        while st:
            q = st.pop(); w += term[q]; c += 1; nmd |= q in named
            if c > 4000 and w > 50: pass
            for v in adj[q]:
                if v not in seen: seen.add(v); st.append(v)
        if w or nmd: parts.append((w, nmd))
    if len(parts) + (1 if term[i] else 0) >= 2: out.append(dict(parts=sorted([p[0] for p in parts], reverse=True)[:6], named=any(p[1] for p in parts), own=term[i], box=o[4], x=o[5][0], y=o[5][1], net=o[6], name=o[7], tile=o[8], id=o[9], con=o[0], area=o[3]))
out.sort(key=lambda q: (q["y"] // 200, q["x"])); print(len(out))
for k, q in enumerate(out): q["lab"] = f"{k} {q['net']}"; print(k, q["parts"], "own", q["own"], "net", q["net"], q["name"], "box", q["box"], "con", q["con"], "area", q["area"], q["tile"])
json.dump(out, open("../out/fieldart.json", "w"))
