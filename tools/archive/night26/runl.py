import subprocess, os, glob, random, time
os.environ["SKIP"]="90"; done=set()
for f in glob.glob("l_*.txt"):
    for l in open(f): done.add(int(l.split()[0]))
L=[int(x) for x in open("rest.txt") if int(x) not in done]; random.Random(2).shuffle(L); open("todo.txt","w").write("\n".join(map(str,L))); t=int(time.time()); print("to do",len(L),flush=True)
P=[subprocess.Popen(["./leak.exe","in.bin","scen_a.bin","base_a.bin","128","64","2",f"l_{t}_{k}.txt","todo.txt",str(k),"8"],creationflags=0x4000) for k in range(8)]
[p.wait() for p in P]; print("done")
