"""comp.py nl net : the whole group of p devices (joined through nets without gates) behind the net, as a graph: every inner node with its devices"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = [t for t in nl["transistors"] if t["type"] == "p" and t["s"] != t["d"]]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in nl["transistors"])
lab = dict(kv.split("=") for kv in sys.argv[3:]); L = {int(k): v for k, v in lab.items()}; f = lambda n: L.get(n, nm.get(n, f"{n}")); by = collections.defaultdict(list)
for t in T: by[t["s"]].append(t); by[t["d"]].append(t)
n0 = int(sys.argv[2]); seen, st, dev = {n0}, [n0], {}
while st:
    m = st.pop()
    for t in by[m]:
        dev[id(t)] = t; o = t["d"] if t["s"] == m else t["s"]
        if o not in seen and not gc[o] and nm.get(o) not in ("VDD", "VSS"): seen.add(o); st.append(o)
print("devices", len(dev), "inner nodes", len(seen) - 1); E = collections.defaultdict(list)
for t in dev.values(): E[tuple(sorted((t["s"], t["d"]), key=lambda n: (n != n0, gc[n] > 0 or n in nm, n)))].append(t)
for (a, b), ts in sorted(E.items(), key=lambda q: (min(t["x"] for t in q[1]) // 400, min(t["y"] for t in q[1]))): print(f"  {f(a):>8s}{'*' if gc[a] else ' '} - {f(b):<8s}{'*' if gc[b] else ' '}", " | ".join(f"{f(t['g'])}({t['x']:.0f},{t['y']:.0f}){'D' if t['g'] in (t['s'], t['d']) else ''}" for t in sorted(ts, key=lambda t: t["y"])))
