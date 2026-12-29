import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim("a113inv.json"); s.load("../out/st8180.npz"); lab = {s.K: "K", s.S: "S", s.R: "R", s.B: "B", s.b: "b", s.RUN: "RUN"}
for i in range(20):
    a = []
    for q in range(4):
        s.quarter(); a.append(f"q{q} S{s.get(s.S)}R{s.get(s.R)}B{s.get(s.B)} RUN{s.get(s.RUN)} page {s.pc()[0]:02X} PL {s.pc()[1]:02X} IR {s.ir():02X}")
        if s.n in (7, 8194, 8195) and q == 1 and False: pass
    print(s.n - 1, " | ".join(a))
s.load("../out/st8180.npz")
while s.n < 8195: s.cycle()
for q in range(2): s.quarter()
print("wake cycle, q1"); s.why(s.PG[0][1], 3, None, 1, lab); s.why(s.PG[4][1], 1, None, 1, lab)
