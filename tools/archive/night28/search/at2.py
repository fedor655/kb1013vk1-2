# сети в точках (металл / кремний) с короткой сводкой; точки читаются из stdin: имя x y
import sys, json, numpy as np, collections
N=sys.argv[1]
nl=json.load(open('chip/chip_netlist_t114m_prom.json',encoding='utf8')); T=nl['transistors']
g={k:np.load(f'{N}/work/gnet{k}.npy',mmap_mode='r') for k in 'MD'}; c={k:np.load(f'{N}/work/gcomp{k}.npy',mmap_mode='r') for k in 'MD'}
s=open('live/data/netlist.js',encoding='utf8').read(); h=json.loads(s[s.index('{'):s.index(';\nCHIP.data')]); import base64
raw=base64.b64decode(s[s.index('CHIP.data="')+11:s.rindex('"')]); o,n,_=h['blocks']['netid']; netid=np.frombuffer(raw,np.uint16,n,o); ix={int(v):i for i,v in enumerate(netid)}
s=open('live/data/names.js',encoding='utf8').read(); nm=json.loads(s[s.index('{'):s.rindex(';')])['nets']
use=collections.defaultdict(list)
for t in T:
    for k in 'gsd': use[t[k]].append(f"{t['type']}({t['x']:g},{t['y']:g}).{k}")
def top(a):
    a=a[(a>=0)&(a!=65535)]; return collections.Counter(a.tolist()).most_common(1)[0][0] if len(a) else None
for l in sys.stdin:
    p=l.split()
    if len(p)<3: continue
    x,y=int(float(p[1])),int(float(p[2])); r=int(p[3]) if len(p)>3 else 3; out=[]
    for k in 'MD':
        q=np.s_[y-r:y+r+1,x-r:x+r+1]; n=top(np.asarray(g[k][q]).ravel()); cc=np.asarray(c[k][q]).ravel(); cc=cc[cc>0]; cc=collections.Counter(cc.tolist()).most_common(1)[0][0] if len(cc) else None
        out.append(f"{k}: " + ('-' if n is None else f"{n} {nl['nets'].get(str(n),{}).get('name') or ''} «{nm.get(str(ix.get(n)),'')}» [{len(use[n])}] {' '.join(use[n][:4]) if len(use[n])<30 else ''}") + f" /к{cc}")
    print(p[0],(x,y),'\n    ',out[0],'\n    ',out[1])
