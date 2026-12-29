# программа, прочитанная независимо по каждому из двух снимков: линейный распознаватель, обученный на одной половине ячеек, судит другую
import numpy as np,cv2,sys,json,collections
N=sys.argv[1]; P='D:/kb1013vk1-2/'
nl=json.load(open(P+'chip/chip_netlist_t114o_prom.json',encoding='utf8')); pairs={(a,b):(g,p) for a,b,g,p in json.load(open(P+'chip/rom_pairs.json'))}; T=[t for t in nl['transistors'] if t.get('tile')=='ROM']; wl={int(k):int(v['name'][6:]) for k,v in nl['nets'].items() if (v.get('name') or '').startswith('ROM_WL')}
key=lambda t:(min(t['s'],t['d']),max(t['s'],t['d'])); cols=sorted(pairs); ci={k:i for i,k in enumerate(cols)}; n=len(cols); A=np.zeros((len(T),n+1)); C=np.zeros((len(T),65)); xs=np.array([t['x'] for t in T]); ys=np.array([t['y'] for t in T])
for i,t in enumerate(T): A[i,ci[key(t)]]=1; A[i,n]=t['y']-5750; C[i,wl[t['g']]]=1; C[i,64]=t['x']-4640
cx=np.linalg.lstsq(A,xs,rcond=None)[0]; cy=np.linalg.lstsq(C,ys,rcond=None)[0]; have={(key(t),wl[t['g']]) for t in T}
cells=[]; 
for k in cols:
    for r in range(64): y=cy[r]; x=cx[ci[k]]+cx[n]*(y-5750); y=y+cy[64]*(x-4640); cells.append((k,r,float(x),float(y),(k,r) in have))
one=np.array([c[4] for c in cells]); rng=np.random.RandomState(1); fold=rng.randint(0,5,len(cells)); S={}
for nm,f in (('без металла','/work/full/nm.npy'),('с металлом','/work/gm.npy')):
    m=np.load(N+f,mmap_mode='r'); x0,y0=2430,5000; I=np.array(m[y0:6520,x0:6860]).astype(np.float32); W,H=6,8; X=np.array([cv2.getRectSubPix(I,(2*W+1,2*H+1),(c[2]-x0,c[3]-y0)).ravel() for c in cells]); X=X-np.array([cv2.getRectSubPix(I,(61,61),(c[2]-x0,c[3]-y0)).reshape(-1,3).mean(0).repeat(1) for c in cells]).repeat((2*W+1)*(2*H+1),0).reshape(len(cells),-1); s=np.zeros(len(cells)); y=np.where(one,1.,-1.)
    for q in range(5):
        tr=fold!=q; mu=X[tr].mean(0); Z=X[tr]-mu; w=np.linalg.solve(Z.T@Z+np.eye(Z.shape[1])*2e4*len(Z)/1000,Z.T@y[tr]); b=y[tr].mean(); s[~tr]=(X[~tr]-mu)@w+b
    # шкала: 0 = середина между классами, 1 = типичная единица, -1 = типичный нуль
    a1,a0=np.median(s[one]),np.median(s[~one]); s=(s-(a1+a0)/2)/((a1-a0)/2); S[nm]=s; bad=np.nonzero((s>0)!=one)[0]; print(nm,'ошибок распознавателя',len(bad),'наименьший запас: единицы %.2f, нули %.2f'%(s[one].min(),-s[~one].max())); 
u,v=S['без металла'],S['с металлом']; print('снимки согласны между собой и не согласны с нами:',[(pairs[cells[i][0]],cells[i][1],round(u[i],2),round(v[i],2),bool(one[i])) for i in np.nonzero(((u>0)==(v>0))&((u>0)!=one))[0]])
o=np.argsort(np.minimum(np.where(one,u,-u),np.where(one,v,-v)))[:40]; print('самый маленький запас:'); 
for i in o: g,p=pairs[cells[i][0]]; print(f"стр {p} бит {g} место {cells[i][1]:02X} ({cells[i][2]:.0f},{cells[i][3]:.0f}) у нас {int(one[i])}: без металла {u[i]:+.2f}, с металлом {v[i]:+.2f}")
json.dump([[pairs[c[0]][1],pairs[c[0]][0],c[1],c[2],c[3],int(c[4]),float(a),float(b)] for c,a,b in zip(cells,u,v)],open(N+'/crc/two.json','w'))
