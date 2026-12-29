import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim("a113inv.json"); s.boot()
while s.n < 8180: s.cycle()
s.save("../out/st8180.npz"); print("saved at", s.n, s.pc())
lab = {s.K: "K", s.S: "S", s.R: "R", s.B: "B", s.b: "b", s.RUN: "RUN"}
while s.n < 8194: s.cycle()
print("cycle", s.n, "page %02X PL %02X" % s.pc())
for q in range(4):
    s.quarter()
    if q in (1, 3): print(f"-- cycle 8194 q{q}"); s.why(s.PG[0][1], 2, None, 1, lab); s.why(s.PG[4][1], 1, None, 1, lab)
