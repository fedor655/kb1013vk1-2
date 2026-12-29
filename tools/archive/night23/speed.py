import sys, time, ctypes; sys.path.insert(0, "../t"); from cosim import *; import simlib
c = Co(sys.argv[1]); c.load(sys.argv[2]); L = simlib.swsim3._lib; K = c.s.c.idx[c.s.K]; N = int(sys.argv[3]); t = time.time(); T0 = c.s.c.toggles().astype(np.int64).sum()
b = L.sim_quarters(K, 0, 4 * N, 6000); dt = time.time() - t; print(f"{N / dt:.0f} cycles/s in the core, {dt / N * 1e6:.0f} us per cycle, unsettled {b}, toggles per cycle {(c.s.c.toggles().astype(np.int64).sum() - T0) / N:.0f}; real time = 16384 cycles/s")
