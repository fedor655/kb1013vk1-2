import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); f = lambda n: nm.get(n, f"{n}({gc[n]}g)")
B = [1158, 1160, 1225, 1230, 1226, 1228, 1229, 1232, 1338, 1335, 1334, 1336, 1337, 1429, 1430, 1432, 1433, 1434, 1528, 1527]; B = [int(x) for x in sys.argv[2].split(",")] if len(sys.argv) > 2 else B
C = json.load(open("../out/rammap.json")); xs = sorted({c["bl"][0] for c in C}, key=lambda b: next(c["x"] for c in C if c["bl"][0] == b))
for i, b in enumerate(xs):
    print(f"col {i:2d} net {b}:", "; ".join(f"{t['type']}({t['x']},{t['y']}) g={f(t['g'])} -> {f(t['d'] if t['s'] == b else t['s'])}" for t in T if b in (t["s"], t["d"]) and t.get("tile") != "RAM"), "| gates:", [(t["type"], t["x"], t["y"]) for t in T if t["g"] == b])
