"""sides.py [nl.json] : the strip beside every gate window (both ends of the channel) and beside every contact square, taken at the lowest brightness level at which it is closed
(88 ... 136).  Everything that shares a strip is one net.  -> out/sides.pkl : S = [(kind, index, side, level, label, gap, net)], groups; prints what would be merged"""
import json, sys, numpy as np, collections, pickle
LV = (88, 96, 104, 112, 120, 128, 136); nl = json.load(open(sys.argv[1] if len(sys.argv) > 1 else "chip_netlist.json")); T = nl["transistors"]; A = json.load(open("../out/allct.json"))
M = {t: np.load(f"lev_{t}.npy", mmap_mode="r") for t in LV}; P = {t: dict(np.load(f"lev_{t}.npz")) for t in LV}; H, W = M[88].shape
def okreg(p):
    a, th, vi, ol, Am = p["st"][:, 4], p["th"], p["viol"], p["olive"], p["A"]
    o = ((th <= 15.5) & (a <= 5000)) | ((vi < .3) & (Am <= 124.5)) | ((ol >= .15) & (Am <= 124.5)); o &= a >= 12; o[0] = False; return o
OK = {t: okreg(P[t]) for t in LV}
inrom = lambda x, y: 2440 < x < 7000 and 4690 < y < 6480
inram = lambda x, y: 2560 < x < 6560 and 1560 < y < 2520
def own_at(t, x, y, lim=6000):
    q = np.asarray(M[t][max(0, y - 1):y + 2, max(0, x - 1):x + 2]).ravel(); q = q[q > 0]
    if not len(q): return 0
    v = int(np.bincount(q).argmax()); return v if P[t]["st"][v, 4] < lim else 0
wlab = {t: set() for t in LV}; dev = []
for i, d in enumerate(T):
    if str(d["tile"]) in ("ROM", "RAM", "TREE", "ROMT") or inrom(d["x"], d["y"]): continue
    x, y = int(round(d["x"])), int(round(d["y"])); o = {t: own_at(t, x, y) for t in LV}; dev.append((i, x, y, o))
    for t in LV:
        if o[t]: wlab[t].add(o[t])
csq = []
for i, c in enumerate(A):
    if inrom(c["x"], c["y"]) or inram(c["x"], c["y"]): continue
    x, y = int(round(c["x"])), int(round(c["y"])); csq.append((i, x, y, {t: own_at(t, x, y) for t in LV}))
clab = {t: {o[t]: i for i, x, y, o in csq if o[t]} for t in LV}
def walk(t, x, y, dx, dy, own, half, reach):
    S, st = M[t], P[t]["st"]; hit = collections.Counter(); gap = {}
    for off in range(-half, half + 1):
        xx, yy = x + (off if dy else 0), y + (off if dx else 0); dark = 0; out = own == 0
        for s in range(1, reach):
            px, py = xx + dx * s, yy + dy * s
            if not (0 <= px < W and 0 <= py < H): break
            v = int(S[py, px])
            if v == own and own: dark = 0; continue
            if v == 0: dark += 1; continue
            if st[v, 4] < 12: continue
            if dark >= 1: hit[v] += 1; gap[v] = min(gap.get(v, 99), dark)
            break
    if not hit: return None
    v, n = hit.most_common(1)[0]; return (v, gap[v]) if n >= 2 else None
def strip(x, y, dx, dy, o, half, reach, ct=None):
    last = None
    for t in LV:
        r = walk(t, x, y, dx, dy, o[t], half, reach)
        if r is None: continue
        v, g = r
        if v in wlab[t]: return ("G", t, v, g)
        if v in clab[t] and clab[t][v] != ct: return ("C", t, v, g)
        if OK[t][v] and P[t]["st"][v, 4] >= 24: return ("S", t, v, g)
        last = ("F", t, v, g)
    return last
S = []
for i, x, y, o in dev:
    d = T[i]; a, b = ((0, -1), (0, 1)) if d["orient"] == "v" else ((-1, 0), (1, 0)); w = d.get("win") or [6, 6, 30]; half = max(1, min(3, (w[0] if d["orient"] == "v" else w[1]) // 2 - 1)); along = (w[1] if d["orient"] == "v" else w[0])
    for q, dr in (("s", a), ("d", b)): S.append(("dev", i, q, strip(x, y, *dr, o, half, along // 2 + 16), d[q]))
for i, x, y, o in csq:
    c = A[i]
    for q, dr in dict(u=(0, -1), d=(0, 1), l=(-1, 0), r=(1, 0)).items():
        h2 = (c["h"] if dr[1] else c["w"]) // 2; S.append(("ct", i, q, strip(x, y, *dr, o, max(2, min(5, (c["w"] if dr[1] else c["h"]) // 2 - 1)), h2 + 14, ct=i), c["metal"]))
pickle.dump(dict(S=S), open("../out/sides.pkl", "wb"))
print("device sides", sum(s[0] == "dev" for s in S), collections.Counter((s[3][0] if s[3] else None) for s in S if s[0] == "dev")); print("levels", collections.Counter(s[3][1] for s in S if s[3] and s[3][0] == "S"))
print("contact sides", collections.Counter((s[3][0] if s[3] else None) for s in S if s[0] == "ct"))
# gap of contacts whose strip has the contact's net / another net (nets of strips from the device sides)
reg = collections.defaultdict(collections.Counter)
for s in S:
    if s[0] == "dev" and s[3] and s[3][0] == "S" and s[4] is not None: reg[s[3][1:3]][s[4]] += 1
same, diff = collections.Counter(), collections.Counter()
for s in S:
    if s[0] == "ct" and s[3] and s[3][0] == "S" and s[3][1:3] in reg and s[4] is not None:
        n = reg[s[3][1:3]].most_common(1)[0][0]; (same if n == s[4] else diff)[s[3][3]] += 1
print("gap, same net", sorted(same.items())); print("gap, other net", sorted(diff.items()))
