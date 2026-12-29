"""nearchk.py nl.json [r=26] : transistors with a dangling / self-shorted terminal near the places touched by the override lists"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; r = 26
ov = json.load(open(r"D:/kb1013vk1-2/chip/overrides_chip.json", encoding="utf-8"))
g = collections.Counter(t["g"] for t in T); sd = collections.Counter(t[k] for t in T for k in "sd"); nm = {int(k): v.get("name") for k, v in nl["nets"].items() if v.get("name")}
def bad(t):
    b = [k for k in "sd" if t[k] is not None and sd[t[k]] == 1 and not g.get(t[k]) and t[k] not in nm]
    if t["s"] == t["d"]: b.append("S=D")
    if t["g"] in (t["s"], t["d"]): b.append("G=SD")
    if t["g"] is not None and t["g"] not in sd and t["g"] not in nm: b.append("undriven gate")
    return b
for key in ("cross", "gatewin", "wires"):
    for c in ov[key]:
        out = [(round(t["x"]), round(t["y"]), t["type"], t["g"], t["s"], t["d"], bad(t)) for t in T if abs(t["x"] - c[0]) < r and abs(t["y"] - c[1]) < r and bad(t)]
        if out: print(key, c[:2], out)
