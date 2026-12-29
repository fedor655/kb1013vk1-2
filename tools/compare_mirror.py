"""Self-consistency check: two mirrored copies of the same cell must give the
same transistors and the same connectivity.

Usage: python -I compare_mirror.py <netlist.json> <axis_x> <dy> <xmin> <xmax>
A transistor at (x, y) with xmin <= x < axis is expected at (2*axis - x, y + dy).
Prints unmatched transistors on both sides, type mismatches and connectivity
conflicts (a net of the left copy that maps to two different nets on the right).
"""
import sys, json
from collections import defaultdict

nl = json.load(open(sys.argv[1]))
axis, dy, xmin, xmax = float(sys.argv[2]), float(sys.argv[3]), float(sys.argv[4]), float(sys.argv[5])
T = nl["transistors"]
left = [t for t in T if xmin <= t["x"] < axis - 2]
right = [t for t in T if axis + 2 < t["x"] <= xmax]
centre = [t for t in T if abs(t["x"] - axis) <= 2]

def find_match(t, pool, tol=3.5):
    ex, ey = 2 * axis - t["x"], t["y"] + dy
    best = None
    for u in pool:
        dd = abs(u["x"] - ex) + abs(u["y"] - ey)
        if abs(u["x"] - ex) <= tol and abs(u["y"] - ey) <= tol and (best is None or dd < best[0]):
            best = (dd, u)
    return best[1] if best else None

pairs, un_l = [], []
used = set()
for t in left:
    u = find_match(t, [r for r in right if r["id"] not in used])
    if u is None:
        un_l.append(t)
    else:
        used.add(u["id"]); pairs.append((t, u))
un_r = [r for r in right if r["id"] not in used]

print(f"left {len(left)}  right {len(right)}  on axis {len(centre)}  matched pairs {len(pairs)}")
print("unmatched LEFT :", [(t["id"], t["x"], t["y"], t["type"]) for t in un_l])
print("unmatched RIGHT:", [(t["id"], t["x"], t["y"], t["type"]) for t in un_r])
tm = [(t["id"], u["id"], t["type"], u["type"]) for t, u in pairs if t["type"] != u["type"]]
print("type mismatches:", tm)

# connectivity: map left nets -> right nets through matched terminals
m = defaultdict(set)
for t, u in pairs:
    m[t["g"]].add(u["g"])
    # source/drain are interchangeable
    ls, rs = {t["s"], t["d"]}, {u["s"], u["d"]}
    if len(ls) == 2 and len(rs) == 2:
        a, b = sorted(ls, key=str); c, d = sorted(rs, key=str)
        m[("sd", t["id"])] = {("pair", u["id"])}
# simple per-terminal consistency using g and the unordered s/d set
gmap = defaultdict(set)
sdmap = defaultdict(set)
for t, u in pairs:
    gmap[t["g"]].add(u["g"])
conf = {k: v for k, v in gmap.items() if len(v) > 1}
print("gate-net conflicts (left net -> several right nets):", conf)

# try to build a consistent bijection including s/d (greedy)
net_map = {}
bad = []
def assign(a, b, why):
    if a is None or b is None: return
    if a in net_map and net_map[a] != b:
        bad.append((a, net_map[a], b, why))
    else:
        net_map[a] = b
for t, u in pairs:
    assign(t["g"], u["g"], f"g of T{t['id']}/T{u['id']}")
for _ in range(3):
    for t, u in pairs:
        ls, rs = [t["s"], t["d"]], [u["s"], u["d"]]
        if ls[0] in net_map and net_map[ls[0]] in rs:
            other = rs[1] if net_map[ls[0]] == rs[0] else rs[0]
            assign(ls[1], other, f"sd of T{t['id']}/T{u['id']}")
        elif ls[1] in net_map and net_map[ls[1]] in rs:
            other = rs[1] if net_map[ls[1]] == rs[0] else rs[0]
            assign(ls[0], other, f"sd of T{t['id']}/T{u['id']}")
inv = defaultdict(set)
for a, b in net_map.items(): inv[b].add(a)
merges = {b: sorted(a) for b, a in inv.items() if len(a) > 1}
print("net mapping conflicts:", bad[:30])
print("right nets that several left nets map to (possible split/merge):", merges)
