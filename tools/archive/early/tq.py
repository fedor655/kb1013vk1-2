"""tq.py <netlist> x,y[,r] ... : transistors near points with g/s/d nets (names), plus net fan-in summary for ids given as n=ID"""
import json, sys, math
nl=json.load(open(sys.argv[1])); T=nl["transistors"]; nets=nl["nets"]
def nm(n):
    v=nets.get(str(n),{}); return f"{n}({v['name']})" if v.get("name") else str(n)
for a in sys.argv[2:]:
    if a.startswith("n="):
        n=int(a[2:]); g=[t for t in T if t["g"]==n]; sd=[t for t in T if n in (t["s"],t["d"])]
        print(f"net {nm(n)}: gates {len(g)}, s/d {len(sd)}")
        for t in sd[:40]: print(f"    sd {t['type']} ({t['x']},{t['y']}) g={nm(t['g'])} s={nm(t['s'])} d={nm(t['d'])}")
        continue
    p=[float(v) for v in a.split(",")]; x,y=p[0],p[1]; r=p[2] if len(p)>2 else 3
    hits=[t for t in T if math.hypot(t["x"]-x,t["y"]-y)<=r]
    print(f"@({x},{y}) r{r}: " + ("none" if not hits else ""))
    for t in hits: print(f"    {t['type']} ({t['x']},{t['y']}) g={nm(t['g'])} s={nm(t['s'])} d={nm(t['d'])}")
