"""oneside.py nl.json : nets with gates that no chain of p transistors joins to VDD, or no chain of n transistors to VSS -> out/oneside.json"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; VDD = {k for k, v in nm.items() if v == "VDD"}; VSS = {k for k, v in nm.items() if v == "VSS"}; gc = collections.Counter(t["g"] for t in T); by = {"p": collections.defaultdict(list), "n": collections.defaultdict(list)}; pos = {}
for t in T:
    pos.setdefault(t["g"], (t["x"], t["y"])); 
    if t["s"] != t["d"]: by[t["type"]][t["s"]].append(t); by[t["type"]][t["d"]].append(t)
def reach(n, ty, rail, stop):
    seen = {n}; Q = collections.deque([(n, 0)])
    while Q:
        m, l = Q.popleft()
        for t in by[ty][m]:
            if t["g"] in (rail if ty == "p" else stop) and False: continue
            o = t["d"] if t["s"] == m else t["s"]
            if o in rail: return True
            if o in seen or o in stop or l > 16: continue
            seen.add(o); Q.append((o, l + 1))
    return False
# transmission gates: a net may get the missing half through a pair n + p; allow one crossing of types
def reach2(n, rail, other):
    seen = {n}; Q = collections.deque([n])
    while Q:
        m = Q.popleft()
        for ty in "pn":
            for t in by[ty][m]:
                o = t["d"] if t["s"] == m else t["s"]
                if o in rail: return True
                if o in seen or o in other or gc.get(o, 0) > 12: continue
                seen.add(o); Q.append(o)
    return False
out = []
for n in gc:
    if n in VDD or n in VSS: continue
    u, d = reach(n, "p", VDD, VSS), reach(n, "n", VSS, VDD)
    if u and d: continue
    u2, d2 = reach2(n, VDD, VSS), reach2(n, VSS, VDD); drv = [(t["type"], t["x"], t["y"]) for ty in "pn" for t in by[ty][n]]
    out.append(dict(net=n, name=nm.get(n), gates=gc[n], up=u, down=d, up2=u2, down2=d2, at=pos[n], drv=drv[:8]))
A = [o for o in out if not (o["up2"] and o["down2"])]; print("nets with gates", len(gc), "one-sided", len(out), "even through pass gates", len(A)); json.dump(out, open("../out/oneside.json", "w"))
for o in sorted(A, key=lambda o: -o["gates"]): print(o["net"], o["name"] or "", f"{o['gates']}g", "UP" if o["up"] else "up*" if o["up2"] else "--", "DOWN" if o["down"] else "down*" if o["down2"] else "--", "gate at", o["at"], "drivers", o["drv"][:5])
