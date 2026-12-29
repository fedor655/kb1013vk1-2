"""bridge.py : pieces in the open field (pockets.py) or never closed (closedT) whose removal splits their net into parts that each carry transistor terminals -> out/bridge.json"""
import numpy as np, json, pickle, collections
cl = pickle.load(open("closedT.pkl", "rb")); D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
C = np.load("egraph_comp.npy"); gid = {int(k): x for k, x in json.load(open("egraph_gid.json")).items()}; kid = {k: j for j, k in enumerate(key)}
adj = collections.defaultdict(list)
for j in np.nonzero(~rem)[0]: u, v = int(E[j, 0]), int(E[j, 1]); adj[u].append((v, j)); adj[v].append((u, j))
term = collections.Counter()
for t in D["TR"]:
    for q in (4, 5, 6):
        if t[q] >= 0: term[t[q]] += 1
pk = {tuple(q["key"]): q for q in json.load(open("../out/pockets2.json"))}; op = {tuple(q["key"]): q for q in json.load(open("../out/openpc.json"))}
cand = {}; cand.update(pk); cand.update(op); out = []
for k, q in cand.items():
    v = kid.get(k)
    if v is None or gid.get(int(C[v])) is None: continue
    seen = {v}; parts = []
    for w, j in adj[v]:
        if w in seen: continue
        st = [w]; seen.add(w); T = 0; N = 0; first = [KINDS[int(E[j, 2])], float(E[j, 3]), float(E[j, 4])]
        while st:
            a = st.pop(); T += term[a]; N += 1
            for b, _ in adj[a]:
                if b not in seen: seen.add(b); st.append(b)
        parts.append((T, N, first))
    p = [x for x in parts if x[0] > 0]
    if len(p) >= 2: q = dict(q); q["parts"] = sorted(p, reverse=True); q["net"] = gid.get(int(C[v])); q["closed"] = "/".join(str(x[0]) for x in q["parts"][:4]) + ("!" if cl[k][0] == 0 else ""); out.append(q)
print("candidates", len(cand), "splitting", len(out), "never closed", sum(q["closed"].endswith("!") for q in out)); out.sort(key=lambda q: (not q["closed"].endswith("!"), q["y"] // 200, q["x"])); json.dump(out, open("../out/bridge.json", "w"))
