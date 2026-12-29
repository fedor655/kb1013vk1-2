"""typechk.py : type of every device against the colour of the strips on its S / D axis (three brightness levels) -> out/typechk.json"""
import json, numpy as np, collections, importlib.util, sys
sys.argv = ["devchk.py"]; sp = importlib.util.spec_from_file_location("devchk", "../t/devchk.py"); d = importlib.util.module_from_spec(sp); sp.loader.exec_module(d)
def col(s):
    if s is None or s["c"] != "S": return None
    i = d.P[s["k"]]; v = s["v"]; B, A, ol, vi = float(i["B"][v]), float(i["A"][v]), float(i["olive"][v]), float(i["viol"][v])
    if ol >= .15 or B >= 127: return "n"
    if B <= 113 and A <= 124 and vi < .2: return "p"
    return None
cnt = collections.Counter(); bad = []
for t in d.T:
    x, y = t["x"], t["y"]
    if t["tile"] in ("ROM", "RAM", "IR", "CINV", "TREE", "IRT") or d.inrom(x, y): continue
    c = [w for a in (-1, 0, 1) for b in (-1, 0, 1) for w in d.grid[(int(x) // 16 + a, int(y) // 16 + b)] if w["x0"] - 3 <= x <= w["x1"] + 3 and w["y0"] - 3 <= y <= w["y1"] + 3]
    if not c: continue
    w = min(c, key=lambda q: ((q["x"] - x) ** 2 + (q["y"] - y) ** 2, q["type"] == "man")); ax = ((0, -1), (0, 1)) if t["orient"] == "v" else ((-1, 0), (1, 0))
    k = [col(d.side(w, *q)) for q in ax]; k = [q for q in k if q]
    v = None if not k or len(set(k)) > 1 else k[0]; cnt[(t["type"], v, len(k))] += 1
    if v and v != t["type"]: bad.append(dict(x=x, y=y, type=t["type"], strip=v, n=len(k), g=t["g"], s=t["s"], d=t["d"], o=t["orient"], tile=t["tile"]))
    if len(set(k)) > 1: bad.append(dict(x=x, y=y, type=t["type"], strip="both", n=2, g=t["g"], s=t["s"], d=t["d"], o=t["orient"], tile=t["tile"]))
print(dict(cnt)); bad.sort(key=lambda q: (q["y"] // 200, q["x"])); json.dump(bad, open("../out/typechk.json", "w"))
for q in bad: print((q["x"], q["y"]), q["type"], "->", q["strip"], q["n"], q["o"], q["g"], q["s"], q["d"], q["tile"])
