# крупные окна тонкого окисла: извлечение их пропускало («большое отверстие — не окно»)
import json, sys, collections, numpy as np, cv2
from scipy import ndimage as ndi
from concurrent.futures import ThreadPoolExecutor
N=sys.argv[1]
tl=json.load(open(f'{N}/work/tiles/tiles.json'))['tiles']
nl=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T=nl['transistors']; C=nl['caps']
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r')
def one(t):
    z=np.load(f"{N}/work/tiles/{t['id']}/labels.npz"); pc=z['pc']; l,n=ndi.label(pc==3); out=[]
    ar=np.bincount(l.ravel())
    for i,sl in enumerate(ndi.find_objects(l),1):
        if ar[i]<260: continue
        y0,y1,x0,x1=sl[0].start,sl[0].stop,sl[1].start,sl[1].stop
        m=l[sl]==i; g=np.array(nm[t['oy']+y0:t['oy']+y1,t['ox']+x0:t['ox']+x1]); lab=cv2.cvtColor(g,cv2.COLOR_BGR2LAB)[m].astype(float).mean(0)
        cx,cy=t['ox']+(x0+x1)/2,t['oy']+(y0+y1)/2; c=t['core']
        out.append(dict(b=[t['ox']+x0,t['oy']+y0,t['ox']+x1,t['oy']+y1],area=int(ar[i]),lab=[round(v) for v in lab],core=c[0]<=cx<c[2] and c[1]<=cy<c[3],tile=t['id'],edge=x0==0 or y0==0 or x1==pc.shape[1] or y1==pc.shape[0],
          chroma=round(((lab[1]-128)**2+(lab[2]-128)**2)**.5,1)))
    return out
with ThreadPoolExecutor(3) as ex: R=[w for r in ex.map(one,tl) for w in r]
P=np.array([(t['x'],t['y']) for t in T]+[(c['x'],c['y']) for c in C])
print('крупных светлых областей',len(R))
R=[w for w in R if w['core']]
R.sort(key=lambda w:-w['area'])
json.dump(R,open(f'{N}/pub/bigw.json','w'))
for w in R:
    b=w['b']; w['n']=int(((P[:,0]>=b[0]-3)&(P[:,0]<=b[2]+3)&(P[:,1]>=b[1]-3)&(P[:,1]<=b[3]+3)).sum())
print('в ядрах',len(R))
for w in R[:140]: print(w['area'],w['b'],f"{w['b'][2]-w['b'][0]}x{w['b'][3]-w['b'][1]}",'Lab',w['lab'],'цвет',w['chroma'],'приборов',w['n'],'край' if w['edge'] else '')
