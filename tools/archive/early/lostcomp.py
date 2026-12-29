"""lostcomp.py a.json b.json x0 x1 y0 y1 [N]: transistors complete in a but not in b (matched by position), and why"""
import sys, json
from collections import defaultdict, Counter
def load(fn):
    nl = json.load(open(fn)); T = nl["transistors"]
    sd = defaultdict(list); g = defaultdict(list)
    for t in T:
        for k in ("s", "d"):
            if t[k] is not None: sd[t[k]].append(t)
        if t["g"] is not None: g[t["g"]].append(t)
    name = {int(k) for k, v in nl["nets"].items() if v.get("name")}
    return nl, T, sd, g, name
A, B = load(sys.argv[1]), load(sys.argv[2])
x0, x1, y0, y1 = map(float, sys.argv[3:7]); N = int(sys.argv[7]) if len(sys.argv) > 7 else 30
def state(M, t):
    nl, T, sd, g, name = M
    drv = lambda n: n is not None and (len(sd[n]) > 0 or n in name)
    con = lambda n: n is not None and (len(sd[n]) > 1 or len(g[n]) > 0 or n in name)
    return drv(t["g"]), con(t["s"]), con(t["d"])
bpos = defaultdict(list)
for t in B[1]: bpos[(round(t["x"] / 3), round(t["y"] / 3))].append(t)
def match(t):
    k = (round(t["x"] / 3), round(t["y"] / 3))
    c = [u for dx in (-1, 0, 1) for dy in (-1, 0, 1) for u in bpos[(k[0] + dx, k[1] + dy)] if u["type"] == t["type"]]
    return min(c, key=lambda u: abs(u["x"] - t["x"]) + abs(u["y"] - t["y"])) if c else None
why = Counter(); out = []
for t in A[1]:
    if not (x0 <= t["x"] < x1 and y0 <= t["y"] < y1) or str(t.get("tile", "")).startswith("ROM"): continue
    sa = state(A, t)
    if not all(sa): continue
    u = match(t)
    if u is None: why["gone"] += 1; out.append(("gone", t, None)); continue
    sb = state(B, u)
    if all(sb): continue
    r = "+".join(k for k, ok in zip("gsd", sb) if not ok); why[r] += 1; out.append((r, t, u))
print(dict(why))
for r, t, u in out[:N]:
    if u is None: print(f"  gone {t['type']} ({t['x']:.0f},{t['y']:.0f})"); continue
    nlA, TA, sdA, gA, _ = A
    drvA = [(d['x'], d['y']) for d in sdA[t['g']]][:4]
    print(f"  {r:5s} {t['type']} ({t['x']:.0f},{t['y']:.0f}) gate net a {t['g']} drivers {[(round(x), round(y)) for x, y in drvA]} | b gate net {u['g']} gates {len(B[3][u['g']])}")
