"""watch.py nl load.pkl keys from to name=net ... : values of nets at the four quarters of each cycle (cycles counted from the loaded state), beside the operation of the reference"""
import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co(sys.argv[1]); c.load(sys.argv[2]) if sys.argv[2] != "boot" else c.start("../out/stk.npz"); KEY = dict((int(a.split(":")[0]), a.split(":")[1]) for a in sys.argv[3].split("/") if ":" in a); a, b = int(sys.argv[4]), int(sys.argv[5]); W = [(x.split("=")[0], c.s.net(x.split("=")[1])) for x in sys.argv[6:]]; Q0 = c.s.quarter; rec = []
def q(): Q0(); rec.append([c.s.get(n) for _, n in W])
for i in range(b):
    if i == a: c.s.quarter = q
    c.cyc(KEY.get(i))
    if i >= a: ir = c.s.ir(); rec.append(f"{disasm(ir, 0).split()[0]:5s}")
print("cycle  op    " + " ".join(f"{k:>6s}" for k, _ in W)); i = 0; last = None
for j in range(0, len(rec), 5):
    v = ["".join(str(rec[j + k][w]) for k in range(4)) for w in range(len(W))]
    if v != last: print(f"{a + j // 5:6d} {rec[j + 4]} " + " ".join(f"{x:>6s}" for x in v))
    last = v
