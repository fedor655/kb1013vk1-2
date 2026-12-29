import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.c.drive(s.ACL, 1)
W = {l: s.net(p) for l, p in (x.split("@") for x in sys.argv[2].split(","))}
for i in range(int(sys.argv[3])):
    r = []
    for q in range(4): s.quarter(); r.append("".join(str(s.get(n)) for n in W.values()))
    print(i, " ".join(W) if i == 0 else "", " ".join(r), "unsettled", s.un)
