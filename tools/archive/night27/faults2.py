"""faults2.py : the end of the fault test -> live/data/faults.js.   To the results in the game (night26/faults.py, kinds 0-6) come the programs that are in no game, the factory modes, the cold starts and the leaking charge: kind 7 = the game does without it, these do not"""
import json, base64, glob, re, collections, sys, numpy as np
sys.path.insert(0,"../mut"); from prep import load
P="D:/kb1013vk1-2/"
H,D=load(); nd=H["nd"]; x,y,ty,g,a,b=(D[k].astype(int) for k in ("x","y","type","gate","a","b"))
s=open("../faults_after_game.js",encoding="utf8").read(); F=json.loads(s[s.index("{"):s.rindex("}")+1]); kind=np.frombuffer(base64.b64decode(F["kind"]),np.uint8).copy(); at=np.frombuffer(base64.b64decode(F["at"]),np.uint8).copy()
seen={}
for f in glob.glob("m[2-9]_job_*.txt")+glob.glob("d3_out_*.txt")+glob.glob("v1_out_*.txt"):
    job=f[:2] if f[:2] in ("d3","v1") else re.search(r"job_(\w+?)_\d",f)[1]; leak=f[0:2] in ("m4","m5")
    for l in open(f):
        w=l.split()
        if len(w)>=3 and w[2] not in ("none","no-island") and int(w[0]) not in seen: seen[int(w[0])]=(job+("+leak" if leak else ""),int(w[1]),w[2])
n0=int((kind[:nd]==0).sum()); hit=[t for t in seen if t<nd and kind[t]==0]
for t in hit: kind[t]=7; at[t]=min(255,round(8*np.log2(max(1,seen[t][1]))))
rom5=int((kind[nd:]==5).sum()); kind[nd:][kind[nd:]==5]=7; F["bits"]=[int(len(kind)-nd),0]                                        # every bit of the program was shown on the pads in the reading mode (readout.js), the 64th row was jumped to (row63.js)
c=collections.Counter(kind[:nd].tolist()); F["kind"]=base64.b64encode(kind.tobytes()).decode(); F["at"]=base64.b64encode(at.tobytes()).decode(); F["sum"]=[int(c[0]+c[6]),int(c[1]),int(c[2]),int(c[3]),int(c[4]),int(c[6]),int(c[7])]
how=collections.Counter(("service: reading" if seen[t][0].startswith("d") else "service: commands from outside" if seen[t][0].startswith("t") else "power-on" if seen[t][0].startswith("c") else "divider" if seen[t][0].startswith("v") else "other programs")+(" with leaking charge" if "leak" in seen[t][0] else "") for t in hit)
print("silent in the game",n0,"| now noticed",len(hit),dict(how),"| still silent",int(c[0])); print("noticed in all",nd-c[0]-c[6],"of",nd,f"= {100*(nd-c[0]-c[6])/nd:.1f} %, twins",c[6],"silent",c[0],f"= {100*c[0]/nd:.1f} %"); json.dump([int(t) for t in range(nd) if kind[t]==0],open("silent.json","w"))
if "write" in sys.argv: open(P+"live/data/faults.js","w",encoding="utf8",newline="\n").write("window.FAULTS="+json.dumps(F,ensure_ascii=False,separators=(",",":"))+";\n"); print("written, sum",F["sum"])
