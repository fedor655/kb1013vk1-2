"""nb.py nl net [net ...] : devices that the net drives (gate) and that drive it (channel), with names"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); f = lambda n: nm.get(n, f"{n}({gc[n]}g)")
for a in sys.argv[2:]:
    n = int(a) if a.isdigit() else {v: k for k, v in nm.items()}[a]
    print(f"== {f(n)}"); [print(f"   channel {t['type']}({t['x']},{t['y']}) g={f(t['g'])} other={f(t['d'] if t['s'] == n else t['s'])}") for t in T if n in (t["s"], t["d"])]; [print(f"   gate of {t['type']}({t['x']},{t['y']}) {f(t['s'])} - {f(t['d'])}") for t in T if t["g"] == n][:0]
    for t in T:
        if t["g"] == n: print(f"   gate of {t['type']}({t['x']},{t['y']}) {f(t['s'])} - {f(t['d'])}")
