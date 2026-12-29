# рядом: кремний и металл, неучтённые куски обведены (металл красным, кремний жёлтым), провода схемы слегка подкрашены зелёным
import cv2, sys, json, numpy as np
N,out=sys.argv[1:3]; x0,y0,x1,y1=map(int,sys.argv[3:7]); s=float(sys.argv[7])
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); m=np.load(f'{N}/work/gm.npy',mmap_mode='r')
r=np.s_[y0:y1,x0:x1]; a=np.array(nm[r]); b=np.array(m[r])
L=json.load(open(f'{N}/pub/lonely2.json')); T=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8'))['transistors']
for im,k,cf,gf,col in ((a,'D','gcompD','gnetD',(0,230,255)),(b,'M','gcompM','gnetM',(0,0,255))):
    c=np.asarray(np.load(f'{N}/work/{cf}.npy',mmap_mode='r')[r]); g=np.asarray(np.load(f'{N}/work/{gf}.npy',mmap_mode='r')[r])
    ids=np.array([o[2] for o in L[k] if o[0]>=60]); u=np.isin(c,ids).astype(np.uint8); ok=((g>=0)&(g!=65535))
    im[ok]=(im[ok]*0.72+np.array([40,150,40])*0.28).astype(np.uint8)
    cs,_=cv2.findContours(u,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(im,cs,-1,col,3)
for t in T:
    x,y=int(t['x'])-x0,int(t['y'])-y0
    if 0<=x<x1-x0 and 0<=y<y1-y0:
        for im in (a,b): cv2.circle(im,(x,y),4,(255,120,0) if t['type']=='p' else (200,0,200),-1)
im=np.hstack([a,np.full((a.shape[0],8,3),255,np.uint8),b]); im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA)
cv2.imwrite(out,im,[cv2.IMWRITE_JPEG_QUALITY,86]); print(out,im.shape)
