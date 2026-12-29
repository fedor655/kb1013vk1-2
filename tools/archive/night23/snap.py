"""snap.py nl out.npz cycles : values of all nets in every quarter of the first cycles of the program after the reset; every cycle is compared with the reference"""
import sys; sys.path.insert(0, "../t"); from cosim import *
c = Co(sys.argv[1]); c.start("../out/stk.npz"); s, N = c.s, int(sys.argv[3]); S = np.zeros((N, 4, len(s.c.net)), np.uint8); ok = 0
r = c.r; q = r.seq; bad = 0
for i in range(N):
    for k in range(4): s.quarter(); S[i, k] = s.c.state()
    c.pos += 1
    while len(r.seq) <= c.pos + 2: r.step()
    a, x = s.addr(), s.ir(); good = a == fold(r.seq[c.pos]) and x == int(s.rom[fold(r.seq[c.pos - 1])]); bad += not good
print("cycles", N, "wrong", bad, "nets", S.shape[2], "that change", int((S.reshape(-1, S.shape[2]).min(0) != S.reshape(-1, S.shape[2]).max(0)).sum())); np.savez_compressed(sys.argv[2], snaps=S, nets=np.array([int(n) for n in s.c.net]))
