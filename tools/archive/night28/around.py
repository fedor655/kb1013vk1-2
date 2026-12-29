"""around.py netlist net [net ...] : which transistors hang on the wire and what the wire drives; names from the live page"""
import json, sys
d = json.load(open(sys.argv[1], encoding="utf8")); T = d["transistors"]; NM = {}
try:
    if "names" not in sys.argv: raise LookupError("номера")
    s = open("live/data/names.js", encoding="utf8").read(); N = json.loads(s[s.index("{"):s.rindex("}") + 1]); NM = {int(k): (v[0] if isinstance(v, list) else v) for k, v in (N.get("nets") or N.get("names") or {}).items()}
except Exception as e: print("без имён", e)
q = lambda n: f"{n}" + ("(VDD)" if n == 95 else "(VSS)" if n == 90 else "(VM)" if n == 94 else f"[{NM[n]}]" if n in NM else "")
for a in sys.argv[2:]:
    n = int(a); print("== провод", q(n))
    for i, t in enumerate(T):
        if n in (t["s"], t["d"]): print("   ключ", i, t["type"], "затвор", q(t["g"]), "|", q(t["s"] if t["d"] == n else t["d"]), "|", round(t["x"]), round(t["y"]), t.get("wl"))
    for i, t in enumerate(T):
        if t["g"] == n: print("   правит", i, t["type"], "|", q(t["s"]), "-", q(t["d"]), "|", round(t["x"]), round(t["y"]))
