"""terms.py nl net [max] : all series chains of p devices from the net to VDD (inner nodes without gates), written as products; shared prefixes are shown as a tree"""
import json, sys, collections
nl = json.load(open(sys.argv[1])); T = nl["transistors"]; nm = {int(k): v["name"] for k, v in nl["nets"].items() if v.get("name")}; gc = collections.Counter(t["g"] for t in T); by = collections.defaultdict(list)
lab = dict(kv.split("=") for kv in sys.argv[3:]); L = {int(k): v for k, v in lab.items()}
for t in T:
    if t["type"] == "p" and t["s"] != t["d"]: by[t["s"]].append(t); by[t["d"]].append(t)
name = lambda n: L.get(n, nm.get(n, str(n))); n0 = int(sys.argv[2]); cnt = [0]
def tree(m, came, lev, seen):
    for t in sorted(by[m], key=lambda t: t["y"]):
        if t is came or cnt[0] > 400: continue
        o = t["d"] if t["s"] == m else t["s"]
        if o in seen: continue
        cnt[0] += 1; end = nm.get(o) == "VDD"; print("  " * lev + f"{name(t['g'])}=0 ({t['x']:.0f},{t['y']:.0f})" + (" -> VDD" if end else f" -> VSS!" if nm.get(o) == "VSS" else f"  [{o}{'' if not gc[o] else f' {gc[o]}g'}]"))
        if not end and nm.get(o) != "VSS" and lev < 26: tree(o, t, lev + 1, seen | {o})
print("net", name(n0), "gates", gc[n0]); tree(n0, None, 1, {n0})
