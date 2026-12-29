import sys, json, math, collections
sys.path.insert(0, r"D:/kb1013vk1-2/tools")
import numpy as np, swsim2
nl=json.load(open(sys.argv[1])); T=nl["transistors"]
pos={}
for t in T:
    for k in ("g","s","d"): pos.setdefault(t[k],[]).append((t["x"],t["y"]))
c=swsim2.Chip(nl)
K=4272
c.reset_toggles()
c.drive(K,1); ok=c.settle(20000)
tg=c.toggles()
tg=tg.astype(np.int64); idx=np.argsort(-tg)[:40]; print("iters",c.iterations(),"nodes toggled",int((tg>0).sum()))
print("settle ok",ok)
for i in idx:
    n=int(c.net[i]); p=pos.get(n,[(0,0)])
    print(f"  net {n} toggles {tg[i]} val {c.get(n)} at ~({int(np.median([q[0] for q in p]))},{int(np.median([q[1] for q in p]))}) n={len(p)}")
