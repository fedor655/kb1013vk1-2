# какие куски металла и кремния ни к одному транзистору не относятся
import numpy as np, json, collections, sys
N=sys.argv[1]; P=sys.argv[2]
nl=json.load(open(f'{P}/chip/chip_netlist_t114m_prom.json',encoding='utf8'))
used=collections.Counter()
for t in nl['transistors']:
    for k in 'gsd': used[t[k]]+=1
caps=collections.Counter()
for c in nl['caps']:
    for k in ('a','b','g','s','d','net','n1','n2'):
        if k in c and isinstance(c[k],int): caps[c[k]]+=1
print('cap example',nl['caps'][0])
gm=np.load(f'{N}/work/gnetM.npy',mmap_mode='r'); gd=np.load(f'{N}/work/gnetD.npy',mmap_mode='r'); print(gm.shape,gm.dtype,gd.shape,gd.dtype)
res={}
for nm,g in (('M',gm),('D',gd)):
    area=collections.Counter(); bb={}
    for y in range(0,g.shape[0],256):
        a=np.asarray(g[y:y+256]); ok=(a>=0)&(a!=65535)
        ys,xs=np.nonzero(ok); v=a[ok]
        o=np.argsort(v,kind='stable'); v=v[o]; xs=xs[o]; ys=ys[o]
        if not len(v): continue
        u,i,c=np.unique(v,return_index=True,return_counts=True)
        x0=np.minimum.reduceat(xs,i); x1=np.maximum.reduceat(xs,i); y0=np.minimum.reduceat(ys,i); y1=np.maximum.reduceat(ys,i)
        for k,n,p,q,r,s in zip(u.tolist(),c.tolist(),x0.tolist(),x1.tolist(),y0.tolist(),y1.tolist()):
            area[k]+=n; b=bb.get(k)
            bb[k]=(p,y+r,q,y+s) if b is None else (min(b[0],p),min(b[1],y+r),max(b[2],q),max(b[3],y+s))
    lone=[(area[k],k,bb[k]) for k in area if used[k]==0 and caps[k]==0]
    lone.sort(reverse=True)
    print(nm,'кусков',len(area),'без приборов',len(lone),'площадь доля %.3f'%(sum(a for a,_,_ in lone)/max(1,sum(area.values()))))
    for a,k,b in lone[:45]: print('  ',a,k,b,(nl['nets'].get(str(k)) or {}).get('name'))
    res[nm]=[(a,int(k),b) for a,k,b in lone]
json.dump(res,open(f'{N}/pub/lonely.json','w'))
