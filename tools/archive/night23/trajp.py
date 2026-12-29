"""traj.py nl cycles [bits]: plays the game on the core SWSIM and prints speed and check sums of the values of all nets (every 64 cycles)"""
import sys; sys.path.insert(0, "../t"); from lock import *; import ctypes, simlib, zlib, random; F = float(os.environ.get('MHZ', '2500'))
N = int(sys.argv[2]); c = Co(sys.argv[1]); c.s.load("../out/stk.npz"); L = simlib.swsim3._lib; s = c.s; d = s.dev; com = lambda p, n: ({p["s"], p["d"]} & {n["s"], n["d"]}).pop(); ix = s.c.idx
if len(sys.argv) > 3: L.sim_max_bits(int(sys.argv[3]))
scan = (ctypes.c_int * 2)(ix[com(d(5326.5, 6727, "p"), d(5341, 6848, "n"))], ix[com(d(4948.5, 6703, "p"), d(4948, 6820, "n"))]); K = (ctypes.c_int * 4)(*[ix[n] for n in c.Kpad]); rows = (ctypes.c_int * 2)(0, 0)
while s.q: s.quarter()
rnd = random.Random(7); st = (ctypes.c_longlong * 4)(); crc = 0; marks = []; t = time.time(); tc = 0.0; a = [0] * 4; bad = 0; at = 0; ev = [(12000, 1, 4), (16000, 1, 0)]; x = 20000
while x < N: ev.append((x, 0, 1 << rnd.randrange(4))); y = x + rnd.randint(1500, 7000); ev.append((y, 0, 0)); x = y + rnd.randint(300, 5000)
for z in range(400000, N, 400000): ev += [(z, 1, rnd.choice((4, 4, 2, 1))), (z + 3000, 1, 0)]
ev.sort(); buf = np.zeros(len(s.c.net), np.uint8); STEP = 64
for i in range(0, N, STEP):
    while ev and ev[0][0] <= i: _, r, v = ev.pop(0); rows[r] = v
    t1 = time.perf_counter(); bad += L.sim_game(ix[s.K], scan, K, rows, STEP, 6000); tc += time.perf_counter() - t1
    L.sim_get_all(buf.ctypes.data); crc = zlib.crc32(buf.tobytes(), crc)
    if (i + STEP) % (N // 8 // STEP * STEP) == 0:
        L.sim_stats(st); q = list(st); print(f"cycle {i + STEP}: {(i + STEP - at) / tc:.0f} c/s, asked {(q[0] - a[0]) / (i + STEP - at):.0f}, computed {(q[1] - a[1]) / (i + STEP - at):.2f}, tables {q[3] / 1e6:.1f} MB, sum {crc:08x}, unsettled {bad}"); pr = (ctypes.c_ulonglong * 16)(); L.sim_prof(pr); D = i + STEP - at; f = 2.5e3; print("   us per cycle: settle %.1f evaluate %.1f compute %.1f (rom %.1f ram %.1f rest %.1f) | per cycle: schedule %.0f (dropped %.0f) changes %.0f uses %.0f evaluate calls %.0f; computes rom %.2f ram %.2f rest %.2f" % (pr[5] / D / F, pr[4] / D / F, pr[0] / D / F, pr[1] / D / F, pr[2] / D / F, pr[3] / D / F, pr[8] / D, pr[9] / D, pr[10] / D, pr[11] / D, pr[15] / D, pr[12] / D, pr[13] / D, pr[14] / D)); a = q; at = i + STEP; tc = 0
