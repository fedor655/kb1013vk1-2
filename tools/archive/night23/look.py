"""look.py nl state n0 n1 name=net|x/y/k ... : values of nets in the four quarters of the cycles n0..n1"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.load(sys.argv[2]); a, b = int(sys.argv[3]), int(sys.argv[4]); W = [(k.split("=")[0], s.net(k.split("=")[1])) for k in sys.argv[5:]]
while s.n < a: s.cycle()
R = {k: [] for k, _ in W}; irs = []
while s.n < b:
    for q in range(4):
        s.quarter()
        for k, n in W: R[k].append(str(s.get(n)))
    irs.append(f"{s.ir():02X}")
print("cycle".rjust(12), " ".join(f"{a + i:<4d}" for i in range(b - a))); print("IR".rjust(12), " ".join(f"{x:<4s}" for x in irs))
for k, _ in W: print(k.rjust(12), " ".join("".join(R[k][4 * i:4 * i + 4]) for i in range(b - a)))
