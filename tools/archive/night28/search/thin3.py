import json, sys, numpy as np, cv2
N=sys.argv[1]; Z=json.load(open(f'{N}/pub/thin.json')); nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); out=[]
for w,k in Z:
    n=max(w[2]-w[0],w[3]-w[1])
    if n<48: continue
    a=np.array(nm[w[1]-1:w[3]+1,w[0]-1:w[2]+1]); lab=cv2.cvtColor(a,cv2.COLOR_BGR2LAB).astype(float)
    p=lab.reshape(-1,3); p=p[p[:,0]>=np.percentile(p[:,0],60)].mean(0); ch=((p[1]-128)**2+(p[2]-128)**2)**.5
    if p[0]>=150 and ch<=19.5: out.append((w,k,round(p[0]),round(p[1]-128),round(p[2]-128),n))
print(len(out)); json.dump(out,open(f'{N}/pub/thin3.json','w'))
tiles=[]; WW,HH=200,120
for w,k,L,a,b,n in out:
    cx,cy=(w[0]+w[2])/2,(w[1]+w[3])/2; bw,bh=w[2]-w[0]+44,w[3]-w[1]+36; s=max(0.55,bw/WW,bh/HH); hw,hh=int(WW*s/2),int(HH*s/2); x0,y0=int(cx-hw),int(cy-hh)
    g=np.array(nm[max(0,y0):y0+2*hh,max(0,x0):x0+2*hw]); im=cv2.resize(g,(WW,HH),interpolation=cv2.INTER_AREA if s>1 else cv2.INTER_CUBIC); f=WW/(2*hw)
    cv2.rectangle(im,(int((w[0]-x0)*f)-3,int((w[1]-y0)*f)-3),(int((w[2]-x0)*f)+3,int((w[3]-y0)*f)+3),(0,0,255),1)
    c=np.full((HH+13,WW+4,3),30,np.uint8); c[12:12+HH,:WW]=im; cv2.putText(c,f"{k}{w[0]},{w[1]} {w[2]-w[0]}x{w[3]-w[1]} {L},{a},{b}",(2,9),0,0.33,(255,255,255),1,cv2.LINE_AA); tiles.append(c)
per=70; cols=7
for p in range(0,len(tiles),per):
    t=tiles[p:p+per]; t+=[np.zeros_like(tiles[0])]*(-len(t)%cols); cv2.imwrite(f'{N}/pub/th_{p//per}.jpg',np.vstack([np.hstack(t[i:i+cols]) for i in range(0,len(t),cols)]),[cv2.IMWRITE_JPEG_QUALITY,80])
