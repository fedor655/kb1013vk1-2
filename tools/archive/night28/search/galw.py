import cv2, json, sys, numpy as np
N=sys.argv[1]
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); m=np.load(f'{N}/work/gm.npy',mmap_mode='r')
nl=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T=nl['transistors']; C=nl['caps']
q=[w for w in json.load(open(f'{N}/pub/miss.json'))['miss'] if w['where']=='']
q.sort(key=lambda w:(w['b'][1]//130,w['cx'])); json.dump(q,open(f'{N}/pub/missq.json','w'))
S=2; H=60; Wd=84; tiles=[]
for i,w in enumerate(q):
    cx,cy=int(w['cx']),int(w['cy']); bw,bh=w['b'][2]-w['b'][0],w['b'][3]-w['b'][1]; k=max(1,(bw+24)/Wd,(bh+20)/H); hw,hh=int(Wd*k/2),int(H*k/2)
    r=np.s_[max(0,cy-hh):cy+hh,max(0,cx-hw):cx+hw]; out=[]
    for a in (nm,m):
        im=cv2.resize(np.array(a[r]),(Wd*S,H*S),interpolation=cv2.INTER_AREA if k>S else cv2.INTER_CUBIC); f=Wd*S/(2*hw); g=H*S/(2*hh)
        b=w['b']; cv2.rectangle(im,(int((b[0]-cx+hw)*f)-3,int((b[1]-cy+hh)*g)-3),(int((b[2]-cx+hw)*f)+3,int((b[3]-cy+hh)*g)+3),(0,0,255),1)
        for t in T:
            x,y=t['x']-cx+hw,t['y']-cy+hh
            if 0<=x<2*hw and 0<=y<2*hh: cv2.circle(im,(int(x*f),int(y*g)),3,(255,60,0) if t['type']=='p' else (220,0,220),-1)
        for t in C:
            x,y=t['x']-cx+hw,t['y']-cy+hh
            if 0<=x<2*hw and 0<=y<2*hh: cv2.circle(im,(int(x*f),int(y*g)),3,(0,200,255),-1)
        out.append(im)
    c=np.full((H*S+15,2*Wd*S+4,3),30,np.uint8); c[13:13+H*S,:Wd*S]=out[0]; c[13:13+H*S,Wd*S+2:2*Wd*S+2]=out[1]
    cv2.putText(c,f"{i} {w['type'][0]} {cx},{cy} {bw}x{bh}",(2,10),0,0.36,(255,255,255),1,cv2.LINE_AA); tiles.append(c)
per=40; cols=4
for p in range(0,len(tiles),per):
    t=tiles[p:p+per]; t+=[np.zeros_like(tiles[0])]*(-len(t)%cols); im=np.vstack([np.hstack(t[i:i+cols]) for i in range(0,len(t),cols)]); cv2.imwrite(f'{N}/pub/gw_{p//per}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,82])
print(len(tiles),(len(tiles)+per-1)//per,im.shape)
