# какие провода подходят к каждой площадке
import json, sys, collections, numpy as np, base64
N=sys.argv[1]; gM=np.load(f'{N}/work/gnetM.npy',mmap_mode='r')
nl=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T=nl['transistors']
P=[(p['x'],p['y'],p['x0'],p['y0'],p['x1'],p['y1']) for p in json.load(open(f'{N}/work/pads2.json'))]
extra=[(1160,2620),(1160,2950),(1155,3190),(1155,3530),(1155,3800),(1150,5430),(9260,2515),(9250,3140),(4965,7090)]
for x,y in extra: P.append((x,y,x-104,y-104,x+104,y+104))
s=open('live/data/names.js',encoding='utf8').read(); nm=json.loads(s[s.index('{'):s.rindex(';')])['nets']
s=open('live/data/netlist.js',encoding='utf8').read(); h=json.loads(s[s.index('{'):s.index(';\nCHIP.data')]); raw=base64.b64decode(s[s.index('CHIP.data="')+11:s.rindex('"')]); o,n,_=h['blocks']['netid']; ix={int(v):i for i,v in enumerate(np.frombuffer(raw,np.uint16,n,o))}
W=json.load(open('live/pads.json')); seg={}
def near(x,y,ty): return min((t for t in T if t['type']==ty),key=lambda t:(t['x']-x)**2+(t['y']-y)**2)
for k,(p,q) in W['segments'].items():
    a=near(*map(float,p.split(',')),'p'); b=near(*q,'n'); c=({a['s'],a['d']}&{b['s'],b['d']}).pop(); seg[c]=k
use=collections.Counter(t[k] for t in T for k in 'gsd')
P.sort(key=lambda p:(0 if p[1]<900 else 1 if p[0]>8900 else 2 if p[1]>6900 else 3, p[0] if p[1]<900 else p[1] if p[0]>8900 else -p[0] if p[1]>6900 else -p[1]))
out=[]
for i,(x,y,x0,y0,x1,y1) in enumerate(P):
    c=collections.Counter()
    for m in (4,8,14):
        for q in (np.s_[y0-m:y0+6,x0-m:x1+m],np.s_[y1-6:y1+m,x0-m:x1+m],np.s_[y0-m:y1+m,x0-m:x0+6],np.s_[y0-m:y1+m,x1-6:x1+m]):
            a=np.asarray(gM[q]).ravel(); a=a[(a>=0)&(a!=65535)]; c.update(a.tolist())
    top=c.most_common(6); print(i,(x,y),[(k,v,seg.get(k) or nl['nets'].get(str(k),{}).get('name') or nm.get(str(ix.get(k)),'')[:40],use[k]) for k,v in top])
