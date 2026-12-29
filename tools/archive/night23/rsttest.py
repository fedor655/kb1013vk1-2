import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim("simk.json", phys=float(sys.argv[1])); s.boot(); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; last = None
D = {k: s.net(p) for k, p in dict(rst="8043/1320.5/g", div8="6674/3058.5/d", d0=str(s.dev(6744, 2510)["g"]), d1="1485", d2="1497", d3="1529").items()}
for i in range(int(sys.argv[2])):
    s.quarter(); v = tuple(s.get(n) for n in (rst, s9))
    if v != last: print("cycle", s.n, "quarter", s.q, "rst", v[0], "last stage", v[1]); last = v
print("S R B b", [s.get(n) for n in (s.S, s.R, s.B, s.b)], "n", s.n)
