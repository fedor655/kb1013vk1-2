# из найденных окон убрать обычные контакты; остаток показать на обоих слоях
import json, sys, numpy as np, cv2
N=sys.argv[1]
tl=json.load(open(f'{N}/work/tiles/tiles.json'))['tiles']; con=[]; 
for t in tl:
    for w in json.load(open(f"{N}/work/tiles/{t['id']}/netlist.json"))['windows']:
        if w['type'] in('contact',): con.append((w['x0']+t['ox'],w['y0']+t['oy'],w['x1']+t['ox'],w['y1']+t['oy']))
con=np.array(sorted(set(con)))
R=[w for w in json.load(open(f'{N}/pub/bigw2.json')) if w['n']==0]; q=[]
for w in R:
    b=w['b']; s=con[(con[:,0]<b[2])&(con[:,2]>b[0])&(con[:,1]<b[3])&(con[:,3]>b[1])]
    ov=sum(max(0,min(c[2],b[2])-max(c[0],b[0]))*max(0,min(c[3],b[3])-max(c[1],b[1])) for c in s.tolist())
    if ov>0.45*w['area']: continue
    ch=(w['lab'][1]**2+w['lab'][2]**2)**.5; w['ch']=round(ch,1); q.append(w)
print('осталось',len(q)); q.sort(key=lambda w:(w['b'][1]//500,w['b'][0])); json.dump(q,open(f'{N}/pub/bigw3.json','w'))
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); m=np.load(f'{N}/work/gm.npy',mmap_mode='r')
T=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T,C=T['transistors'],T['caps']
tiles=[]; WW,HH=168,130
for i,w in enumerate(q):
    b=w['b']; cx,cy=(b[0]+b[2])/2,(b[1]+b[3])/2; bw,bh=b[2]-b[0]+30,b[3]-b[1]+26; k=max(0.5,bw/WW,bh/HH); hw,hh=int(WW*k/2),int(HH*k/2); x0,y0=int(cx-hw),int(cy-hh); out=[]
    for a in (nm,m):
        g=np.array(a[max(0,y0):y0+2*hh,max(0,x0):x0+2*hw]); im=cv2.resize(g,(WW,HH),interpolation=cv2.INTER_AREA if k>1 else cv2.INTER_CUBIC); f=WW/(2*hw)
        cv2.rectangle(im,(int((b[0]-x0)*f)-2,int((b[1]-y0)*f)-2),(int((b[2]-x0)*f)+2,int((b[3]-y0)*f)+2),(0,0,255),1)
        for L,col in ((T,None),(C,(0,200,255))):
            for t in L:
                x,y=(t['x']-x0)*f,(t['y']-y0)*f
                if 0<=x<WW and 0<=y<HH: cv2.circle(im,(int(x),int(y)),3,col or ((255,60,0) if t['type']=='p' else (220,0,220)),-1)
        out.append(im)
    c=np.full((HH+14,2*WW+4,3),30,np.uint8); c[13:13+HH,:WW]=out[0]; c[13:13+HH,WW+2:2*WW+2]=out[1]
    cv2.putText(c,f"{i} {b[0]},{b[1]} {b[2]-b[0]}x{b[3]-b[1]} t{w['th']:.0f} c{w['ch']:.0f}",(2,10),0,0.36,(255,255,255),1,cv2.LINE_AA); tiles.append(c)
per=36; cols=4
for p in range(0,len(tiles),per):
    t=tiles[p:p+per]; t+=[np.zeros_like(tiles[0])]*(-len(t)%cols); im=np.vstack([np.hstack(t[i:i+cols]) for i in range(0,len(t),cols)]); cv2.imwrite(f'{N}/pub/bw_{p//per}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,82])
print('страниц',(len(tiles)+per-1)//per)
