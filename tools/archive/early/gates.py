"""gates.py <netlist> x0,y0,x1,y1 [focus=NET,..]: recognise static CMOS gates whose output is driven inside the box.
For every net with S/D on transistors in the box: pull-up = p network VDD->X, pull-down = n network X->VSS, built from
series/parallel chains through internal nets (2 S/D, no gate).  Prints  X = f(...)  with p/n expressions, plus pass
devices (S/D not on rails, not part of a recognised network)."""
import json, sys, collections
nl=json.load(open(sys.argv[1])); T=nl["transistors"]; nets=nl["nets"]
x0,y0,x1,y1=map(float,sys.argv[2].split(","))
opt=dict(a.split("=",1) for a in sys.argv[3:] if "=" in a)
name={int(k):v["name"] for k,v in nets.items() if v.get("name")}
VDD={n for n,v in name.items() if v=="VDD"}; VSS={n for n,v in name.items() if v=="VSS"}
def nm(n): return name.get(n,str(n))
sd=collections.defaultdict(list); gu=collections.defaultdict(list)
T=[t for t in T if t["g"] is not None and t["s"] is not None and t["d"] is not None]
for i,t in enumerate(T):
    t["i"]=i
    for k in ("s","d"): sd[t[k]].append(t)
    gu[t["g"]].append(t)
inbox=lambda t: x0<=t["x"]<=x1 and y0<=t["y"]<=y1
def internal(n): return n not in VDD and n not in VSS and len(sd[n])==2 and not gu.get(n)
def paths(start, rail, typ, used, depth=0):
    """all simple paths of typ transistors from start to rail set; returns list of lists of transistors"""
    if depth>6: return []
    out=[]
    for t in sd[start]:
        if t["type"]!=typ or t["i"] in used: continue
        o=t["d"] if t["s"]==start else t["s"]
        if o in rail: out.append([t])
        elif internal(o) or depth<3:
            for p in paths(o, rail, typ, used|{t["i"]}, depth+1): out.append([t]+p)
    return out
cand=sorted({n for t in T if inbox(t) for n in (t["s"],t["d"]) if n is not None} - VDD - VSS)
used_dev=set(); res=[]
for X in cand:
    up=paths(X,VDD,"p",frozenset()); dn=paths(X,VSS,"n",frozenset())
    if not up and not dn: continue
    for p in up+dn:
        for t in p: used_dev.add(t["i"])
    fu=" | ".join("&".join("!"+nm(t["g"]) for t in p) for p in up) or "-"
    fd=" | ".join("&".join(nm(t["g"]) for t in p) for p in dn) or "-"
    ng=len(gu.get(X,[]))
    pos=[(t["x"],t["y"]) for p in up+dn for t in p][:1]
    res.append((X,fu,fd,ng,pos))
foc=set(int(v) for v in opt.get("focus","").split(",") if v)
for X,fu,fd,ng,pos in res:
    tag=""
    if fu=="-" : tag=" [no pull-up]"
    if fd=="-" : tag=" [no pull-down]"
    print(f"{nm(X):>6} <- up[{fu}] dn[{fd}] fanout {ng} @{pos[0] if pos else ''}{tag}")
print("pass / other devices in box:")
for t in T:
    if inbox(t) and t["i"] not in used_dev:
        print(f"   {t['type']} ({t['x']},{t['y']}) g={nm(t['g'])} s={nm(t['s'])} d={nm(t['d'])}")
