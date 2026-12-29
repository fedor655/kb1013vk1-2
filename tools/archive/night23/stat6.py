import os; os.environ["SWSIM"] = "swsim6"
import sys, ctypes, time; sys.path.insert(0, "../t"); from cosim import *; import simlib
c = Co("../out/simk_t114i.json"); c.load("../out/b9.pkl"); L = simlib.swsim3._lib; K = c.s.c.idx[c.s.K]; o = (ctypes.c_longlong * 4)(); last = [0] * 4; t = time.time()
for r in range(6):
    N = 10000; L.sim_quarters(K, 0, 4 * N, 6000); L.sim_stats(o); a = list(o); dt = time.time() - t; t = time.time(); print(f"{N / dt:.0f} c/s, asked per cycle {(a[0] - last[0]) / N:.0f}, computed per cycle {(a[1] - last[1]) / N:.1f}, islands {a[2]}, tables {a[3] / 1e6:.0f} MB"); last = a
