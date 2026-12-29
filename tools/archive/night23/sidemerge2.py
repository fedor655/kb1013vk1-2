"""sidemerge.py : nets that share a strip according to sides.py -> out/smerge.json (region, nets, members)
A strip counts when a gate window ends on it (certified) or its colour is clearly p+ / n+; template and hand-made devices certify but do not vote (their S / D order is free)."""
import json, pickle, numpy as np, collections
S = pickle.load(open("../out/sides.pkl", "rb"))["S"]; nl = json.load(open("chip_netlist.json")); T = nl["transistors"]; A = json.load(open("../out/allct.json")); cnt = collections.Counter(t[k] for t in T for k in "gsd"); nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}
P = {t: dict(np.load(f"lev_{t}.npz")) for t in (88, 96, 104, 112, 120, 128, 136)}; reg = collections.defaultdict(list); cert = set(); free = ("manual", "CINV", "IR", "IRT")
for s in S:
    r = s[3]
    if not r or r[0] != "S" or r[3] > 8: continue
    if s[0] == "dev": cert.add(r[1:3])
    if s[0] == "dev" and str(T[s[1]]["tile"]) in free: continue
    reg[r[1:3]].append(s)
def colour(r):
    p, v = P[r[0]], r[1]; return p["viol"][v] < .25 and (p["B"][v] <= 114 and p["A"][v] <= 124 or p["olive"][v] > .15) and p["st"][v, 4] >= 40
out = []; single = 0; skipped = 0
for r, L in reg.items():
    p_ = P[r[0]]; line = r[0] in (88, 96, 104) and 5.0 <= p_["th"][r[1]] <= 13.5 and p_["st"][r[1], 4] >= 40
    if r not in cert and not colour(r) and not line: skipped += 1; continue
    n = collections.defaultdict(list)
    for s in L:
        o = T[s[1]] if s[0] == "dev" else A[s[1]]; n[s[4]].append((s[0], o["x"], o["y"], s[2], s[3][3]))
    if len(n) < 2: single += 1; continue
    p = P[r[0]]; out.append(dict(reg=[int(v) for v in r], box=[int(v) for v in p["st"][r[1]]], viol=round(float(p["viol"][r[1]]), 2), olive=round(float(p["olive"][r[1]]), 2), B=round(float(p["B"][r[1]])), cert=r in cert, nets=[[k, cnt.get(k, 0), nm.get(k), v[:6], len(v)] for k, v in sorted(n.items(), key=lambda z: -cnt.get(z[0], 0))]))
print("regions with one net", single, "with several", len(out), "not certified", skipped); json.dump(out, open("../out/smerge.json", "w"))
sz = lambda o: o["nets"][1][1]; print("size of the second net:", collections.Counter(min(9, sz(o)) for o in out)); print("levels", collections.Counter(o["reg"][0] for o in out))
for o in sorted(out, key=lambda o: -sz(o))[:75]: print(o["reg"], o["box"], "v", o["viol"], "o", o["olive"], "B", o["B"], "cert" if o["cert"] else "", [(k[0], k[1], k[2] or "", k[3][0][:4]) for k in o["nets"][:4]])
