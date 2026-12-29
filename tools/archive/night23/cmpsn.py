"""cmpsn.py new.json new.npz old.json old.npz [c0=0] [c1=3] : nets (matched through the gates of the same transistors) whose level differs between two runs, first difference first"""
import json, sys, numpy as np, collections
opt = dict(a.split("=") for a in sys.argv[5:]); N, O = json.load(open(sys.argv[1])), json.load(open(sys.argv[3])); sn, so = np.load(sys.argv[2]), np.load(sys.argv[4]); VN, VO = sn["snaps"], so["snaps"]; iN, iO = {int(n): i for i, n in enumerate(sn["nets"])}, {int(n): i for i, n in enumerate(so["nets"])}
key = lambda t: (round(t["x"]), round(t["y"])); D = {key(t): t for t in O["transistors"]}; vote = collections.defaultdict(collections.Counter); where = {}
for t in N["transistors"]:
    u = next((D[k] for k in ((round(t["x"]) + i, round(t["y"]) + j) for i in (0, -1, 1) for j in (0, -1, 1)) if k in D), None)
    if u and u["type"] == t["type"]: vote[t["g"]][u["g"]] += 1; where.setdefault(t["g"], (t["x"], t["y"]))
nm = {int(k): v["name"] for k, v in N["nets"].items() if v.get("name")}; ng = collections.Counter(t["g"] for t in N["transistors"]); c0, c1 = int(opt.get("c0", 0)), int(opt.get("c1", 3)); res = []
for n, c in vote.items():
    if n in nm and nm[n] in ("VDD", "VSS"): continue
    o, k = c.most_common(1)[0]
    if n not in iN or o not in iO: continue
    a, b = VN[c0:c1 + 1, :, iN[n]].ravel(), VO[c0:c1 + 1, :, iO[o]].ravel(); d = np.nonzero(a != b)[0]
    if len(d): res.append((int(d[0]), -ng[n], n, o, len(c), "".join(map(str, a)), "".join(map(str, b)), where[n], nm.get(n, "")))
res.sort(); print(len(res), "of", len(vote), "nets differ"); mx = int(opt.get("max", 60))
for r in res[:mx]: print(f"c{c0 + r[0] // 4}q{r[0] % 4} net {r[2]}{' ' + r[8] if r[8] else ''} ({-r[1]} gates) old {r[3]}{' SPLIT ' + str(r[4]) if r[4] > 1 else ''} new {' '.join(r[5][i:i + 4] for i in range(0, len(r[5]), 4))} old {' '.join(r[6][i:i + 4] for i in range(0, len(r[6]), 4))} at {r[7]}")
