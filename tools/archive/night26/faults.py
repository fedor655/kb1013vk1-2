"""faults.py : results of mut.exe -> live/data/faults.js   kind of every transistor (0 nothing seen, 1 program, 2 memory, 3 picture, 4 buttons or sound, 5 a bit of the program that the exams did not come to, 6 a twin does the same work) and
when it was noticed (8 x log2 of the cycle), the examples for the page and the numbers"""
import glob, json, collections, sys, base64, re, numpy as np
sys.path.insert(0,"."); from prep import load
P="D:/kb1013vk1-2/"; N="D:/kb1013-work"
H,D=load(); nd,nt=H["nd"],H["nt"]; g,a,b,ty,x,y=(D[k].astype(int) for k in ("gate","a","b","type","x","y")); rail=set(D["vdd"].tolist())|set(D["vss"].tolist())
def res(sc,mode):
    r={}
    for f in glob.glob(f"r_{sc}_{mode}_*.txt"):
        for l in open(f):
            q=l.split()
            if len(q)>=4: r[int(q[0])]=(int(q[2]),q[3])
    return r
A,B=res("a",1),res("b",1); LK={}                                                  # LK: the same cuts while the charge of all floating wires leaks away (leak.c); the healthy chip lives through it without an error
for f in glob.glob(N+"/leak/l_*.txt"):
    for l in open(f):
        q=l.split()
        if len(q)>=4: LK[int(q[0])]=(int(q[2]),q[3])
K={"program":1,"swing":1,"memory":2,"display":3,"pads":3,"buttons":4,"sound":4,"none":0}; kind=np.zeros(nt,np.uint8); at=np.zeros(nt,np.uint8); late=leaky=0
by=collections.defaultdict(list)
for t in range(nd): by[frozenset((a[t],b[t]))].append(t)
for t in range(nd):
    c,k=A[t]
    if k=="none" and B.get(t,(0,"none"))[1]!="none": c,k=B[t]; c+=80000; late+=1
    if k=="none" and LK.get(t,(0,"none"))[1]!="none": c,k=LK[t]; leaky+=1
    kind[t]=K[k]; at[t]=min(255,round(8*np.log2(max(1,c-70)))) if k!="none" else 0
    if k=="none" and a[t]!=b[t]:
        o=[u for u in by[frozenset((a[t],b[t]))] if u!=t]
        if any(ty[u]==ty[t] and g[u]==g[t] for u in o) or (any(ty[u]!=ty[t] for u in o) and a[t] not in rail and b[t] not in rail): kind[t]=6
# bits of the program: the exams compare the command register at every fetch, so a bit of an address that was gone through would be seen at once
cov=set()
for f in glob.glob(N+"/out/cov*.json"):
    try: cov|=set(json.load(open(f)))
    except Exception: pass
net=H["reg"]; bits=np.load(P+"chip/rom/rom_bits.npy"); G=np.array(json.load(open(P+"chip/rom/rom_grid.json"))["crossings"]); sys.path.insert(0,P+"tools"); from sm5a_emu import PAGE_OF_COLUMN as PC
seen=miss=other=0; X0,Y0=G[...,0],G[...,1]
for t in range(nd,nt):
    d=np.hypot(X0-x[t],Y0-y[t]); r,c=np.unravel_index(d.argmin(),d.shape)
    if d[r,c]>6: kind[t]=5; other+=1; continue                       # row 63: never addressed
    p=PC[c%30]; ad=p<<6|r
    if ad in cov: kind[t]=1; seen+=1
    else: kind[t]=5; miss+=1
logic=collections.Counter(kind[:nd].tolist()); print("logic and memory:",dict(logic),"of",nd,"noticed only in the long run",late,"only with leaking charge",leaky,"tried with it",len(LK),"| program bits gone through",seen,"not",miss,"row 63",other,"| addresses",len(cov))
rest=[t for t in range(nd) if kind[t]==0]; print("nothing seen and no twin:",len(rest),"of them in the long run already",sum(t in B for t in rest)); json.dump(rest,open("rest2.json","w"))
show=[["Заяц",[5646],"Ключ вывода экрана 4.3: заяц больше не появится"],["Волк справа",[5624],"Ключ вывода экрана 1.2: волк не повернётся вправо"],["Цифра",[5628],"Ключ вывода экрана 7.2: у цифры единиц пропадёт средняя черта"],["Звук",[4459],"Транзистор в цепи пищалки"],["Счёт",[6802],"Транзистор в ячейке памяти, где лежат единицы счёта"],["Зависание",[2614],"Транзистор счётчика команд"],["Дублёр",[849],"Рядом стоит транзистор, который делает ту же работу"]]
d=dict(kind=base64.b64encode(kind.tobytes()).decode(),at=base64.b64encode(at.tobytes()).decode(),sum=[int(logic[0]+logic[6]),int(logic[1]),int(logic[2]),int(logic[3]),int(logic[4]),int(logic[6])],bits=[seen,miss],n=nd,show=show)
open(P+"live/data/faults.js","w",encoding="utf8",newline="\n").write("window.FAULTS="+json.dumps(d,ensure_ascii=False,separators=(",",":"))+";\n"); print("sum",d["sum"])
