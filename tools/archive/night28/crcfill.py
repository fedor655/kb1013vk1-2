# место 3F на каждой странице своё: два значения на выбор (все пары) и три значения 00/80/FF
import re,base64,zlib,hashlib,numpy as np,time
s=open('D:/kb1013vk1-2/live/data/rom.js',encoding='utf8').read(); R=bytearray(base64.b64decode(re.search(r'"([A-Za-z0-9+/=]{1000,})"',s)[1])); T=0xcb820c32; S='7e94fc255f32db725d5aa9e196088e490c1a1443'; Z=bytearray(1856); c0=zlib.crc32(bytes(Z)); t0=time.time()
for p in range(29): R[p<<6|63]=0
base=zlib.crc32(bytes(R)); bit=np.zeros((29,8),np.uint32)
for p in range(29):
    for b in range(8): Z[p<<6|63]=1<<b; bit[p,b]=zlib.crc32(bytes(Z))^c0; Z[p<<6|63]=0
val=np.zeros((29,256),np.uint32)
for v in range(256):
    for b in range(8):
        if v>>b&1: val[:,v]^=bit[:,b]
def check(vs):
    q=bytearray(R)
    for p,v in enumerate(vs): q[p<<6|63]=int(v)
    return hashlib.sha1(bytes(q)).hexdigest()==S
found=0; tried=0
for x in range(256):
    bx=base
    for p in range(29): bx^=int(val[p,x])
    for y in range(x+1,256):
        # решить: сумма выбранных (val[p,x]^val[p,y]) = T^bx
        rows=[(int(val[p,x]^val[p,y]),1<<p) for p in range(29)]; piv=[]; 
        for r,m in rows:
            for pr,pm in piv:
                if r^pr<r: r^=pr; m^=pm
            if r: piv.append((r,m)); piv.sort(reverse=True)
        r,m=T^bx,0
        for pr,pm in piv:
            if r^pr<r: r^=pr; m^=pm
        if r==0:
            tried+=1
            if len(piv)==29 and check([y if m>>p&1 else x for p in range(29)]): print('СОВПАЛО',hex(x),hex(y),bin(m)); found+=1
print('пары значений: проверено по SHA-1',tried,'найдено',found,round(time.time()-t0),'с')
A=[0,0x80,0xff]; 
def half(ps):
    a=np.zeros(1,np.uint32)
    for p in ps: a=np.concatenate([a^val[p,v] for v in A])
    return a
L=half(range(15)); H=half(range(15,29)); o=np.argsort(L); Ls=L[o]; w=H^np.uint32(T^base); i0=np.searchsorted(Ls,w,'left'); i1=np.searchsorted(Ls,w,'right'); hit=np.nonzero(i1>i0)[0]; n=0
def dec(k,m): 
    out=[]
    for _ in range(m): out.append(k%(3)); k//=3
    return out
for h in hit:
    for i in range(i0[h],i1[h]):
        k=int(o[i]); a=[]; q=k
        for j in range(14,-1,-1): d=q//3**j; q%=3**j; a.insert(0,A[d])
        b=[]; q=int(h)
        for j in range(13,-1,-1): d=q//3**j; q%=3**j; b.insert(0,A[d])
        n+=1
        if check(a+b): print('СОВПАЛО',a+b); found+=1
print('00/80/FF: проверено',n,'найдено',found,round(time.time()-t0),'с')
