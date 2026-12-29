"""gsdpath.py [all] : for every device whose gate is on its own source / drain: the shortest chain of links from the gate's metal to that terminal"""
import pickle, json, numpy as np, collections, sys
D = pickle.load(open("egraph.pkl", "rb")); key, E, rem = D["key"], np.asarray(D["E"]), np.asarray(D["removed"]); KINDS = ["contact", "ghost", "stitch", "join", "rom", "mline", "ram", "cap", "pad", "bigwin", "crumb", "shadow", "strip"]
C = np.load("egraph_comp.npy"); gid = {int(k): v for k, v in json.load(open("egraph_gid.json")).items()}; nl = json.load(open("chip_netlist.json"))
adj = collections.defaultdict(list)
for i in np.nonzero(~rem)[0]: u, v = int(E[i, 0]), int(E[i, 1]); adj[u].append((v, i)); adj[v].append((u, i))
pos = {(round(t["x"], 1), round(t["y"], 1)): t for t in nl["transistors"]}
def bfs(s, e, lim=200000):
    prev = {s: None}; Q = collections.deque([s])
    while Q and e not in prev:
        u = Q.popleft()
        for v, i in adj[u]:
            if v not in prev: prev[v] = (u, i); Q.append(v)
    if e not in prev: return None
    p = []; u = e
    while prev[u]: v, i = prev[u]; p.append(i); u = v
    return p[::-1]
out = []
for t in D["TR"]:
    q = pos.get((round(t[0], 1), round(t[1], 1)))
    if q is None or q["type"] != t[2] or t[4] < 0: continue
    for k in (5, 6):
        if t[k] >= 0 and C[t[4]] == C[t[k]]: 
            p = bfs(t[4], t[k]); out.append((len(p) if p else 999, t, k, p)); break
out.sort(key=lambda o: (str(o[1][7]).endswith("rescued_c"), o[0]))
for n, t, k, p in out:
    if str(t[7]).endswith("rescued_c") and len(sys.argv) < 2: continue
    n_ = gid.get(int(C[t[4]]))
    print(t[2], (t[0], t[1]), t[7], "net", n_, "terminals", sum(n_ in (a["g"], a["s"], a["d"]) for a in nl["transistors"]), "chain", n, ":", " ".join(f"{KINDS[int(E[i, 2])]}({E[i, 3]:.0f},{E[i, 4]:.0f})" for i in (p or [])[:9]), "..." if p and len(p) > 9 else "")
