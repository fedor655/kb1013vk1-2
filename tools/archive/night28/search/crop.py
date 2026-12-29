# вырезки двух слоёв рядом: python crop.py N out x0 y0 x1 y1 [scale]
import cv2, sys, numpy as np
N,out=sys.argv[1:3]; x0,y0,x1,y1=map(int,sys.argv[3:7]); s=float(sys.argv[7]) if len(sys.argv)>7 else 1
nm=np.load(f'{N}/work/full/nm.npy',mmap_mode='r'); m=np.load(f'{N}/work/full/m.npy',mmap_mode='r')
H=np.load(f'{N}/work/H_global.npy')   # металл -> без металла
a=np.array(nm[max(0,y0):y1,max(0,x0):x1])
Hi=np.linalg.inv(H)
c=np.array([[x0,y0,1],[x1,y0,1],[x1,y1,1],[x0,y1,1]],float)@Hi.T; c=c[:,:2]/c[:,2:]
mx0,my0=np.floor(c.min(0)).astype(int)-8; mx1,my1=np.ceil(c.max(0)).astype(int)+8
mx0,my0=max(0,mx0),max(0,my0)
sub=np.array(m[my0:my1,mx0:mx1])
T=np.array([[1,0,mx0],[0,1,my0],[0,0,1.]]); S=np.array([[1,0,-x0],[0,1,-y0],[0,0,1.]])
b=cv2.warpPerspective(sub,S@H@T,(x1-x0,y1-y0))
v=np.full((a.shape[0],6,3),255,np.uint8)
im=np.hstack([a,v,b[:a.shape[0]]])
if s!=1: im=cv2.resize(im,None,fx=s,fy=s,interpolation=cv2.INTER_AREA if s<1 else cv2.INTER_CUBIC)
cv2.imwrite(out,im,[cv2.IMWRITE_JPEG_QUALITY,90]); print(out,im.shape)
