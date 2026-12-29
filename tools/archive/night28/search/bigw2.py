# окна тонкого окисла по цвету голого кремния, любой величины; что из них не вошло в схему
import json, sys, collections, numpy as np, cv2
from scipy import ndimage as ndi
N=sys.argv[1]
nl=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T=nl['transistors']; C=nl['caps']
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); m=np.load(f'{N}/work/gm.npy',mmap_mode='r')
W=[w for w in json.load(open(f'{N}/pub/wins.json'))] if False else None
P=np.array([(t['x'],t['y']) for t in T]+[(c['x'],c['y']) for c in C])
X0,Y0,X1,Y1=1000,520,9420,7260; S=1400; ov=420; out={}
for oy in range(Y0,Y1,S):
    for ox in range(X0,X1,S):
        a=np.array(nm[oy:min(oy+S+ov,Y1),ox:min(ox+S+ov,X1)]); g=cv2.GaussianBlur(a,(3,3),0.8); lab=cv2.cvtColor(g,cv2.COLOR_BGR2LAB).astype(np.int16)
        L,A,B=lab[...,0],lab[...,1]-128,lab[...,2]-128; ch=np.hypot(A,B)
        k=((L>=150)&(ch<=19)&(A<=-5)&(B<=1)).astype(np.uint8); k=cv2.morphologyEx(k,cv2.MORPH_CLOSE,np.ones((3,3),np.uint8))
        dark=(L<110)
        l,n=ndi.label(k); ar=np.bincount(l.ravel())
        for i,sl in enumerate(ndi.find_objects(l),1):
            if ar[i]<150: continue
            y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop
            if not (ox+x0<ox+S and oy+y0<oy+S): continue
            if x0==0 and ox>X0 or y0==0 and oy>Y0: continue
            Q=np.s_[max(0,y0-3):y1+3,max(0,x0-3):x1+3]; q=(l[Q]==i); ring=cv2.dilate(q.astype(np.uint8),np.ones((5,5),np.uint8)).astype(bool)&~q
            fr=float(dark[Q][ring].mean()); b=(ox+x0,oy+y0,ox+x1,oy+y1)
            # толщина окна
            dt=cv2.distanceTransform(np.pad(q.astype(np.uint8),1),cv2.DIST_L2,3); th=2*float(dt.max())
            mm=np.array(m[oy+Q[0].start:oy+Q[0].stop,ox+Q[1].start:ox+Q[1].stop]); ml=cv2.cvtColor(mm,cv2.COLOR_BGR2LAB)[...,0][:q.shape[0],:q.shape[1]]; met=float((ml[q[:ml.shape[0],:ml.shape[1]]]>150).mean()) if ml.size else 0
            out[b]=dict(b=b,area=int(ar[i]),ring=round(fr,2),th=round(th,1),lab=[int(L[sl][l[sl]==i].mean()),int(A[sl][l[sl]==i].mean()),int(B[sl][l[sl]==i].mean())],metal=round(met,2))
R=list(out.values())
for w in R:
    b=w['b']; w['n']=int(((P[:,0]>=b[0]-3)&(P[:,0]<=b[2]+3)&(P[:,1]>=b[1]-3)&(P[:,1]<=b[3]+3)).sum())
R=[w for w in R if w['ring']>=0.35 and w['metal']>=0.5]
R.sort(key=lambda w:-w['area']); json.dump(R,open(f'{N}/pub/bigw2.json','w'))
q=[w for w in R if w['n']==0]; print('окон',len(R),'без прибора',len(q))
for w in q[:150]: print(w['area'],w['b'],f"{w['b'][2]-w['b'][0]}x{w['b'][3]-w['b'][1]}",'толщ',w['th'],'кольцо',w['ring'],'Lab',w['lab'],'металл',w['metal'])
