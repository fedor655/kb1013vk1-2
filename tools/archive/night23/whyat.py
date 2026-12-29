"""whyat.py nl state cycle quarter depth net[,net] [name=net ...] : conducting paths of nets at the end of that quarter (0..3) of the cycle"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.load(sys.argv[2]); a, q, d = int(sys.argv[3]), int(sys.argv[4]), int(sys.argv[5]); lab = {int(x.split("=")[1]): x.split("=")[0] for x in sys.argv[7:]}
while s.n < a: s.cycle()
for _ in range(q + 1): s.quarter()
for n in sys.argv[6].split(","): s.why(s.net(n), d, None, 0, lab)
