# куски металла и кремния, которых нет в карте проводов готовой схемы
import numpy as np, json, collections, sys, cv2
N=sys.argv[1]
def scan(cf,gf,nm,thr):
    c=np.load(f'{N}/work/{cf}.npy',mmap_mode='r'); g=np.load(f'{N}/work/{gf}.npy',mmap_mode='r'); print(nm,c.shape,c.dtype)
    area=collections.Counter(); hit=collections.Counter(); bb={}
    H=min(c.shape[0],g.shape[0]); W=min(c.shape[1],g.shape[1])
    for y in range(0,H,256):
        a=np.asarray(c[y:min(H,y+256),:W]); b=np.asarray(g[y:min(H,y+256),:W]); ok=a>0 if a.min()>=0 else a>=0
        ys,xs=np.nonzero(ok); v=a[ok]; h=(b[ok]>=0)&(b[ok]!=65535)
        if not len(v): continue
        o=np.argsort(v,kind='stable'); v=v[o]; xs=xs[o]; ys=ys[o]; h=h[o]
        u,i,n=np.unique(v,return_index=True,return_counts=True)
        x0=np.minimum.reduceat(xs,i); x1=np.maximum.reduceat(xs,i); y0=np.minimum.reduceat(ys,i); y1=np.maximum.reduceat(ys,i); hh=np.add.reduceat(h.astype(np.int64),i)
        for k,nn,p,q,r,s,t in zip(u.tolist(),n.tolist(),x0.tolist(),x1.tolist(),y0.tolist(),y1.tolist(),hh.tolist()):
            area[k]+=nn; hit[k]+=t; B=bb.get(k)
            bb[k]=(p,y+r,q,y+s) if B is None else (min(B[0],p),min(B[1],y+r),max(B[2],q),max(B[3],y+s))
    out=[(area[k]-hit[k],area[k],k,bb[k]) for k in area if hit[k]<0.5*area[k] and area[k]>=thr]; out.sort(reverse=True)
    print(nm,'всего кусков',len(area),'вне карты',len(out),'их площадь %.4f'%(sum(o[0] for o in out)/sum(area.values())))
    return out
r={}
r['M']=scan('gcompM','gnetM','металл',150); r['D']=scan('gcompD','gnetD','кремний',150)
json.dump(r,open(f'{N}/pub/lonely2.json','w'))
for k in r:
    print(k)
    for o in r[k][:70]: print('  ',o)
