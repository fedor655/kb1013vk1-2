"""rows.py nl.json : output and storage nets of the address registers (PL bits 0-5 = rows 23, 26 .. 38; PG = rows 9, 12, 15, 18, 6)"""
import json, sys
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; VDD = {k for k, v in nm.items() if v == "VDD"}; VSS = {k for k, v in nm.items() if v == "VSS"}
def sig(t): return [n for n in (t["s"], t["d"]) if n not in VDD and n not in VSS][0]
def row(r):
    y = 1549 + 62.57 * (r - 3)
    for t in T:
        if t["type"] == "p" and 8630 <= t["x"] < 8650 and abs(t["y"] - y) < 6 and (t["s"] in VDD) != (t["d"] in VDD): return sig(t), t["g"], (t["x"], t["y"])
print("PL (out, store, at)", [row(23 + 3 * k) for k in range(6)]); print("PG", [row(r) for r in (9, 12, 15, 18, 6)])
