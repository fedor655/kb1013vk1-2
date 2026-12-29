# par.py k папка_журналов : строки stdin "имя | ПЕР=знач ... | команда"; k процессов сразу, приоритет ниже среднего
import sys, os, subprocess, time
k=int(sys.argv[1]); out=sys.argv[2]; os.makedirs(out,exist_ok=True); jobs=[l.strip().split('|') for l in sys.stdin if l.strip()]; run=[]; t0=time.time()
while jobs or run:
    while jobs and len(run)<k:
        n,e,c=[z.strip() for z in jobs.pop(0)]; env=dict(os.environ); env.update(z.split('=',1) for z in e.split())
        f=open(f'{out}/{n}.txt','w',encoding='utf8'); run.append((n,time.time(),subprocess.Popen(c.split(),stdout=f,stderr=subprocess.STDOUT,env=env,creationflags=0x4000)))
    for r in list(run):
        if r[2].poll() is not None:
            run.remove(r); L=[l for l in open(f'{out}/{r[0]}.txt',encoding='utf8',errors='replace').read().splitlines() if l.strip()]
            print(f"{r[0]}: код {r[2].returncode}, {time.time()-r[1]:.0f} с | {L[-1][:300] if L else ''}",flush=True)
    time.sleep(1)
print('все задания',round(time.time()-t0),'с')
