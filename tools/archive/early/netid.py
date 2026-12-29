"""netid.py old.json new.json NET [NET ...] : the same net in another build of the netlist, found through the
transistors gated by it (matched by type and position within 3 px). Prints old -> new id(s) with vote counts;
for nets without gates the source / drain terminals are used (both sides of each matched transistor)."""
import sys, json, collections
import numpy as np
a = json.load(open(sys.argv[1])); b = json.load(open(sys.argv[2]))
TB = b["transistors"]
grid = collections.defaultdict(list)
for t in TB: grid[(int(t["x"] // 8), int(t["y"] // 8))].append(t)
def match(t):
    best, bd = None, 9.0
    gx, gy = int(t["x"] // 8), int(t["y"] // 8)
    for dx in (-1, 0, 1):
        for dy in (-1, 0, 1):
            for u in grid.get((gx + dx, gy + dy), []):
                if u["type"] != t["type"]: continue
                d = (u["x"] - t["x"]) ** 2 + (u["y"] - t["y"]) ** 2
                if d < bd: best, bd = u, d
    return best
nb = b["nets"]
for n in map(int, sys.argv[3:]):
    votes = collections.Counter(); via = "g"
    for t in a["transistors"]:
        if t["g"] == n:
            u = match(t)
            if u is not None and u["g"] is not None: votes[u["g"]] += 1
    if not votes:
        via = "sd"
        for t in a["transistors"]:
            if n in (t["s"], t["d"]):
                u = match(t)
                if u is None: continue
                other = t["d"] if t["s"] == n else t["s"]
                for k in (u["s"], u["d"]): votes[k] += 1
    name = lambda k: (nb.get(str(k), {}).get("name") or "") if k is not None else ""
    print(f"{n} ->", ", ".join(f"{k}{name(k)}({c})" for k, c in votes.most_common(4)), f"[{via}]")
