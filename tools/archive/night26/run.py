"""run.py scenario mode parts [list file] : runs mut.exe over all numbers that have no result yet, several processes at the lowest priority"""
import subprocess, sys, glob, os, time, random
sc, mode, parts = sys.argv[1], int(sys.argv[2]), int(sys.argv[3]); want = [int(x) for x in open(sys.argv[4])] if len(sys.argv) > 4 else list(range(8464))
done = set()
for f in glob.glob(f"r_{sc}_{mode}_*.txt"):
    for l in open(f):
        q = l.split()
        if len(q) >= 4: done.add(int(q[0]))
todo = [t for t in want if t not in done]; random.Random(1).shuffle(todo); tag = int(time.time()); open(f"todo_{sc}_{mode}.txt", "w").write("\n".join(map(str, todo))); print("to do", len(todo), "done before", len(done), flush=True)
if todo:
    pr = [subprocess.Popen(["./mut.exe", "in.bin", "test", f"scen_{sc}.bin", f"base_{sc}.bin", str(mode), str(k), str(parts), f"r_{sc}_{mode}_{tag}_{k}.txt", f"todo_{sc}_{mode}.txt"], creationflags=0x40) for k in range(parts)]
    t0 = time.time()
    for p in pr: p.wait()
    print("finished in", round(time.time() - t0), "s", [p.returncode for p in pr])
