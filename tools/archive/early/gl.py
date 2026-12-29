"""gl.py <netlist> NET... : list every transistor that has NET as gate or s/d, with positions"""
import json, sys
nl=json.load(open(sys.argv[1])); T=nl["transistors"]; nets=nl["nets"]
def nm(n):
    v=nets.get(str(n),{}); return f"{n}({v['name']})" if v.get("name") else str(n)
for a in sys.argv[2:]:
    n=int(a)
    g=sorted([t for t in T if t["g"]==n], key=lambda t:(t["x"],t["y"]))
    sd=[t for t in T if n in (t["s"],t["d"])]
    print(f"== net {nm(n)}: gates {len(g)}, s/d {len(sd)}")
    for t in sd: print(f"   SD {t['type']} ({t['x']},{t['y']}) g={nm(t['g'])} s={nm(t['s'])} d={nm(t['d'])}")
    for t in g: print(f"   G  {t['type']} ({t['x']},{t['y']}) s={nm(t['s'])} d={nm(t['d'])}")
