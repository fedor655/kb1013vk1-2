# галерея неучтённых кусков: каждая плитка = кремний | металл, кусок обведён
import cv2, json, sys, numpy as np
N=sys.argv[1]; lim=int(sys.argv[2])
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); m=np.load(f'{N}/work/gm.npy',mmap_mode='r')
cD=np.load(f'{N}/work/gcompD.npy',mmap_mode='r'); cM=np.load(f'{N}/work/gcompM.npy',mmap_mode='r')
T=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8'))['transistors']
L=json.load(open(f'{N}/pub/lonely2.json'))
test=[(880,400,1720,900),(880,6780,1330,7400),(8150,6850,9500,7400),(8650,380,9500,960),(2040,1900,2220,2440),(6950,1900,7230,3120),(7080,5040,7460,6590),(2210,5380,2370,5780),(2250,6080,2400,6440),(2590,1440,6560,3110)]
def skip(b):
    x0,y0,x1,y1=b
    if x1-x0>1200 or y1-y0>900: return True
    cx,cy=(x0+x1)/2,(y0+y1)/2
    return any(a<=cx<=c and d<=cy<=e for a,d,c,e in test)
it=[]
for k in 'DM':
    for o in L[k]:
        if o[1]>=lim and not skip(o[3]): it.append((k,o[1],o[2],o[3]))
# слить куски, лежащие рядом
print('кусков',len(it)); boxes=[]
for k,a,i,b in sorted(it,key=lambda t:-t[1]):
    for q in boxes:
        c=q['b']
        if b[0]<=c[2]+30 and b[2]>=c[0]-30 and b[1]<=c[3]+30 and b[3]>=c[1]-30 and max(b[2],c[2])-min(b[0],c[0])<700:
            q['b']=[min(b[0],c[0]),min(b[1],c[1]),max(b[2],c[2]),max(b[3],c[3])]; q['i'].append((k,i,a)); break
    else: boxes.append(dict(b=list(b),i=[(k,i,a)]))
print('мест',len(boxes)); boxes.sort(key=lambda q:(q['b'][1]//400,q['b'][0]))
tiles=[]
for n,q in enumerate(boxes):
    x0,y0,x1,y1=q['b']; x0,y0,x1,y1=max(0,x0-36),max(0,y0-36),x1+36,y1+36; r=np.s_[y0:y1,x0:x1]
    a=np.array(nm[r]); b=np.array(m[r])
    for im,c,k in ((a,cD,'D'),(b,cM,'M')):
        u=np.isin(np.asarray(c[r]),[i for kk,i,_ in q['i'] if kk==k]).astype(np.uint8)
        cs,_=cv2.findContours(u,cv2.RETR_EXTERNAL,cv2.CHAIN_APPROX_SIMPLE); cv2.drawContours(im,cs,-1,(0,230,255) if k=='D' else (0,0,255),2)
    for t in T:
        if x0<=t['x']<x1 and y0<=t['y']<y1:
            for im in (a,b): cv2.circle(im,(int(t['x'])-x0,int(t['y'])-y0),4,(255,60,0) if t['type']=='p' else (220,0,220),-1)
    im=np.hstack([a,np.full((a.shape[0],4,3),255,np.uint8),b]); s=min(560/im.shape[1],300/im.shape[0],2.2); im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_LINEAR)
    c=np.full((330,570,3),40,np.uint8); c[26:26+im.shape[0],4:4+im.shape[1]]=im; cv2.putText(c,f"#{n} {q['b'][0]},{q['b'][1]}-{q['b'][2]},{q['b'][3]} {sum(z[2] for z in q['i'])}px",(6,18),0,0.5,(255,255,255),1,cv2.LINE_AA); tiles.append(c)
    print(n,q['b'],q['i'][:5])
per=8
for p in range(0,len(tiles),per):
    t=tiles[p:p+per]; t+= [np.zeros_like(tiles[0])]*(per-len(t)); im=np.vstack([np.hstack(t[i:i+2]) for i in range(0,per,2)]); cv2.imwrite(f'{N}/pub/gal_{p//per}.jpg',im,[cv2.IMWRITE_JPEG_QUALITY,84])
print('страниц',(len(tiles)+per-1)//per)
