"""dev.py nl.json x0 y0 x1 y1 : devices in a box with their nets (rail names, gate counts of the nets)"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); x0, y0, x1, y1 = map(float, sys.argv[2:6]); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); sd = collections.Counter(t[k] for t in T for k in "sd")
f = lambda n: nm[n] if n in nm else f"{n}({gc[n]}g{sd[n]}t)"
for t in sorted((t for t in T if x0 <= t["x"] <= x1 and y0 <= t["y"] <= y1), key=lambda t: (t["y"], t["x"])): print(f"{t['type']} ({t['x']:.1f},{t['y']:.1f}) {t['orient']} win {t.get('win')} g={f(t['g'])} s={f(t['s'])} d={f(t['d'])} {t.get('tile')}")
