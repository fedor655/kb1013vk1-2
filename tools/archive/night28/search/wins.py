# все окна тонкого окисла, найденные на фото, против готовой схемы: какие окна ничем не стали
import json, sys, collections, numpy as np
N=sys.argv[1]
tl=json.load(open(f'{N}/work/tiles/tiles.json')); tl=tl if isinstance(tl,list) else tl['tiles']
nl=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T=nl['transistors']; C=nl['caps']
gM=np.load(f'{N}/work/gnetM.npy',mmap_mode='r'); gD=np.load(f'{N}/work/gnetD.npy',mmap_mode='r')
W=[]
for t in tl:
    x0,y0=t['ox'],t['oy']; c=t['core']; d=json.load(open(f"{N}/work/tiles/{t['id']}/netlist.json"))
    for w in d['windows']:
        cx,cy=w['cx']+x0,w['cy']+y0
        if not(c[0]<=cx<c[2] and c[1]<=cy<c[3]): continue
        W.append(dict(tile=t['id'],cx=cx,cy=cy,b=(w['x0']+x0,w['y0']+y0,w['x1']+x0,w['y1']+y0),area=w['area'],type=w['type']))
print('окон',len(W),collections.Counter(w['type'] for w in W))
P=np.array([(t['x'],t['y']) for t in T]+[(c['x'],c['y']) for c in C])
test=[(880,400,1720,900),(880,6780,1330,7400),(8150,6850,9500,7400),(2040,1900,2220,2440),(6950,1900,7230,3120),(7080,5040,7460,6590),(2210,5380,2370,5780),(2250,6080,2400,6440)]
ram=(2590,1440,6560,3110); rom=(2430,5010,6830,6480)
inn=lambda x,y,r: r[0]<=x<=r[2] and r[1]<=y<=r[3]
miss=[]; con=[]
for w in W:
    b=w['b']; x,y=w['cx'],w['cy']
    where='test' if any(inn(x,y,r) for r in test) else 'ram' if inn(x,y,ram) else 'rom' if inn(x,y,rom) else ''
    w['where']=where
    if w['type'] in('gate','bar','drop'):
        ok=((P[:,0]>=b[0]-4)&(P[:,0]<=b[2]+4)&(P[:,1]>=b[1]-4)&(P[:,1]<=b[3]+4)).any()
        if not ok: miss.append(w)
    else:
        xi,yi=int(x),int(y); m=np.asarray(gM[yi-4:yi+5,xi-4:xi+5]).ravel(); dd=np.asarray(gD[max(0,b[1]-6):b[3]+7,max(0,b[0]-6):b[2]+7]).ravel()
        m=set(m[(m>=0)&(m!=65535)].tolist()); dd=set(dd[(dd>=0)&(dd!=65535)].tolist())
        w['m'],w['d']=sorted(m)[:4],sorted(dd)[:4]
        if not (m&dd): con.append(w)
print('затворных окон без прибора',len(miss),collections.Counter(w['where'] for w in miss)); print('контактов, где металл и кремний в разных сетях или вне схемы',len(con),collections.Counter(w['where'] for w in con))
json.dump(dict(miss=miss,con=con),open(f'{N}/pub/miss.json','w'))
q=[w for w in miss if w['where'] not in('ram','rom','test')]; q.sort(key=lambda w:-w['area'])
for w in q[:90]: print(w['type'],w['area'],w['b'],w['b'][2]-w['b'][0],'x',w['b'][3]-w['b'][1])
