# тонкие длинные окна внутри сплошной диффузии (по обе стороны на 7..12 точек нет сиреневого поля)
import json, sys, numpy as np, cv2, time
t0=time.time(); N=sys.argv[1]
nl=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T=nl['transistors']; C=nl['caps']
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); X0,Y0,X1,Y1=1000,540,9400,7240; S=1400; O=20; res=[]
P=np.array([(t['x'],t['y']) for t in T]+[(c['x'],c['y']) for c in C]+[(c['x'],c['y']) for c in json.load(open(f'{N}/pub/newcaps.json'))])
def col(k0,k1,hz):                     # окно фильтра: отступы k0..k1 в одну сторону
    n=k1-k0+1; K=np.ones((n,1),np.uint8); return (K if hz else K.T)
def sh(q,k,hz):
    M=np.float32([[1,0,0],[0,1,k]]) if hz else np.float32([[1,0,k],[0,1,0]]); return cv2.warpAffine(q,M,(q.shape[1],q.shape[0]),flags=cv2.INTER_NEAREST)
for oy in range(Y0,Y1,S):
    for ox in range(X0,X1,S):
        a=np.array(nm[oy-O:min(oy+S,Y1)+O,ox-O:min(ox+S,X1)+O]); lab=cv2.cvtColor(cv2.GaussianBlur(a,(3,3),0.6),cv2.COLOR_BGR2LAB); L,A=lab[...,0],lab[...,1]
        dark=(L<98).astype(np.uint8); pur=((A>=126)&(L>=95)).astype(np.uint8)
        for hz in (True,False):
            side=[]
            for sg in (1,-1):
                d=np.zeros_like(dark); p=np.zeros_like(dark)
                for k in (3,4,5): d|=sh(dark,sg*k,hz)
                for k in (7,8,9,10,11,12): p|=sh(pur,sg*k,hz)
                side.append(d&(1-p))
            ok=((L>=132).astype(np.uint8))&side[0]&side[1]
            K=np.ones((1,9),np.uint8); R=np.ones((1,22),np.uint8)
            if not hz: K,R=K.T,R.T
            ok=cv2.morphologyEx(cv2.morphologyEx(ok,cv2.MORPH_CLOSE,K),cv2.MORPH_OPEN,R)
            n,_,st,_=cv2.connectedComponentsWithStats(ok,connectivity=8)
            for x,y,w,h,ar in st[1:]:
                if (h if hz else w)<=12: res.append(((ox-O+int(x),oy-O+int(y),ox-O+int(x+w),oy-O+int(y+h)),'h' if hz else 'v'))
out=[(w,k) for w,k in res if not ((P[:,0]>=w[0]-7)&(P[:,0]<=w[2]+7)&(P[:,1]>=w[1]-7)&(P[:,1]<=w[3]+7)).any()]
T2=[(2040,1900,2220,2440),(6950,1900,7230,3120),(7080,5040,7460,6590),(2210,5380,2370,5780),(2250,6080,2400,6440),(880,400,1720,900),(8150,6850,9500,7400),(880,6780,1330,7400)]
inn=lambda w,r: r[0]<=(w[0]+w[2])/2<=r[2] and r[1]<=(w[1]+w[3])/2<=r[3]
q=[z for z in out if not any(inn(z[0],r) for r in T2)]; rom=[z for z in q if inn(z[0],(2430,5010,6830,6490))]; ram=[z for z in q if inn(z[0],(2590,1440,6560,3110))]; rest=sorted((z for z in q if z not in rom and z not in ram),key=lambda z:(z[0][1]//300,z[0][0]))
print('тонких окон',len(res),'без прибора',len(out),'ПЗУ',len(rom),'ОЗУ',len(ram),'остальные',len(rest),'сек',round(time.time()-t0))
json.dump([[list(w),k] for w,k in rest],open(f'{N}/pub/thin.json','w'))
print(' '.join(f"{k}{w[0]},{w[1]}:{w[2]-w[0]}x{w[3]-w[1]}" for w,k in rest))
