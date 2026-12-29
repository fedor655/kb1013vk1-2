"""nbj.py netlist.json net|x,y ... : what hangs on a wire (numbers of the netlist file)"""
import sys, json, math, collections
import os; P=os.path.join(os.path.dirname(os.path.abspath(__file__)),"../../../chip/")
nl=json.load(open(P+sys.argv[1])); T=nl["transistors"]; nm={int(k):v["name"] for k,v in nl["nets"].items() if v.get("name")}
def name(n): return f"{n}"+(f"<{nm[n]}>" if n in nm else "")
for q in sys.argv[2:]:
    if "," in q: X,Y=map(float,q.split(",")); t=min(T,key=lambda t:math.hypot(t["x"]-X,t["y"]-Y)); n=t["g"]; print("##",t["type"],t["x"],t["y"],"gate",name(t["g"]),"sides",name(t["s"]),name(t["d"]))
    else: n=int(q)
    print(f"== {name(n)}")
    for t in T:
        if t["g"]==n: print("   gate ",t["type"],t["x"],t["y"],name(t["s"]),"-",name(t["d"]))
    for t in T:
        if n in (t["s"],t["d"]): print("   side ",t["type"],t["x"],t["y"],"other",name(t["d"] if t["s"]==n else t["s"]),"gate",name(t["g"]))
