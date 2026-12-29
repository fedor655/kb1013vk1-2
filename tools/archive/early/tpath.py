"""tpath.py <tile dir> ox oy D|M a D|M b : shortest connection path between two elements in a
tile netlist (contacts metal<->diffusion, diffusion<->diffusion, ghost unions)"""
import sys, json
from collections import defaultdict, deque
d, ox, oy = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
s, t = (sys.argv[4], int(sys.argv[5])), (sys.argv[6], int(sys.argv[7]))
n = json.load(open(d + "/netlist.json"))
adj = defaultdict(list)
for c in n["contacts"]:
    els = ([("M", c["metal"])] if c["metal"] else []) + [("D", r) for r in c["diff"]]
    for i in range(len(els)):
        for j in range(i + 1, len(els)):
            adj[els[i]].append((els[j], f"contact#{c['id']} ({c['x'] + ox},{c['y'] + oy}) diff={c['diff']} metal={c['metal']}"))
            adj[els[j]].append((els[i], f"contact#{c['id']} ({c['x'] + ox},{c['y'] + oy}) diff={c['diff']} metal={c['metal']}"))
for a, b, x, y in n.get("ghost", []):
    adj[("D", a)].append((("D", b), f"ghost ({x + ox:.0f},{y + oy:.0f})")); adj[("D", b)].append((("D", a), f"ghost ({x + ox:.0f},{y + oy:.0f})"))
prev = {s: None}; q = deque([s])
while q:
    u = q.popleft()
    if u == t: break
    for v, why in adj[u]:
        if v not in prev: prev[v] = (u, why); q.append(v)
if t not in prev: sys.exit("not connected in the tile netlist (joined at chip level?)")
path = []; u = t
while prev[u]: path.append((prev[u][0], prev[u][1], u)); u = prev[u][0]
for a, why, b in reversed(path): print(f"  {a} -> {b} via {why}")
