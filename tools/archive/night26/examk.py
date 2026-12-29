"""examk.py : the exams of build t114k, two at a time, below normal priority -> out/lock10_s*.txt, out/scr10_s*.txt"""
import subprocess, os, threading, queue, sys
N="D:/kb1013-work"; os.chdir(N+"/work"); env=dict(os.environ, SWSIM="swsim7", OPENBLAS_NUM_THREADS="1"); Q=queue.Queue()
for s in (461,951,462,952,463,953,464,465,466): Q.put(s)
def go():
    while True:
        try: s=Q.get_nowait()
        except queue.Empty: return
        scr=s<900; f=f"../out/{'scr' if scr else 'lock'}10_s{s}.txt"
        if os.path.exists(f) and "player" in open(f,encoding="utf8").read(): continue
        with open(f,"w",encoding="utf8") as o: subprocess.run([sys.executable,"-I","-X","utf8","../t/lock.py","simk_t114k.json","1500000",str(s),f"cover=../out/cov{s}.json"]+(["scramble=8"] if scr else []),stdout=o,stderr=subprocess.STDOUT,env=env,creationflags=0x4000)
        print(s,open(f,encoding="utf8").read()[:200].replace("\n"," "),flush=True)
T=[threading.Thread(target=go) for _ in range(2)]; [t.start() for t in T]; [t.join() for t in T]; print("all done")
