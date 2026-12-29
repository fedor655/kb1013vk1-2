"""runmut2.py list out parts jobs... : the fault test, job after job; what one job has noticed is not tried in the next.  Lowest priority"""
import subprocess, sys, os, time
lst, out, parts = sys.argv[1], sys.argv[2], int(sys.argv[3]); jobs = [j for j in sys.argv[4:] if not j.startswith("-")]; leak = [x[1:] for x in sys.argv[4:] if x.startswith("-")]
left = [int(x) for x in open(lst).read().split()]; t0 = time.time(); print("to try", len(left), flush=True)
for j in jobs:
    open("todo3.txt", "w").write("\n".join(map(str, left))); f = [f"{out}_{j[:-4]}_{k}.txt" for k in range(parts)]
    for q in f:
        if os.path.exists(q): os.remove(q)
    P = [subprocess.Popen(["./mut3.exe", j, "todo3.txt", f[k], str(k), str(parts)] + leak, creationflags=0x40) for k in range(parts)]; [p.wait() for p in P]
    r = {}
    for q in f:
        if os.path.exists(q):
            for l in open(q): w = l.split(); r[int(w[0])] = (int(w[1]), w[2])
    seen = [t for t in left if t in r and r[t][1] not in ("none", "no-island")]; miss = [t for t in left if t not in r]; left = [t for t in left if t not in seen]; print(j, "noticed", len(seen), "left", len(left), "without an answer", len(miss), f"{time.time() - t0:.0f} s", flush=True)
open(out + "_left.txt", "w").write("\n".join(map(str, left)))
