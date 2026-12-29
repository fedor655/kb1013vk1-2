"""corr.py nl.json state cycles : nets of the free run that repeat bits of the reference registers (ACC, BL, BM, C, SKIP, R, BP) at one quarter with a shift of 0..2 cycles"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); rst = s.dev(8043, 1320.5)["g"]
while s.get(rst) == 0 and s.n < 9000: s.quarter()
while s.q: s.quarter()
# reference: registers after the execution of the byte that is in the instruction register
cpu = SM5A(s.rom); cpu.reset(); regs = []; seq = []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset()
while len(seq) < N + 6:
    n0 = len(seq); cpu.step(); r = dict(ACC=cpu.acc, BL=cpu.bl, BM=cpu.bm, C=cpu.c, SK=int(cpu.skip), R=cpu.r, BP=cpu.bp & 15)
    for _ in range(len(seq) - n0): regs.append(r)      # regs[k] = state after the instruction whose last byte is byte k
ad = [q if q < 0x700 else 0x700 | (q & 63) for q in seq]; snaps = []; k0 = None
for i in range(N):
    q4 = []
    for q in range(4): s.quarter(); q4.append(s.c.state().copy())
    snaps.append(q4)
    if i == 0:
        a = s.addr(); k0 = next(k for k in range(1, 8) if ad[k] == a); print("cycle 0 = step", k0)
V = np.array(snaps); print(V.shape); M = V.shape[0]                 # V[i]: byte k0 - 1 + i is in the instruction register
gc = collections.Counter(t["g"] for t in s.T)
for name, bits in (("BL", 4), ("BM", 3), ("ACC", 4), ("C", 1), ("SK", 1), ("BP", 1), ("R", 4)):
    for b in range(bits):
        best = []
        for sh in (-1, 0, 1, 2):
            ref = np.array([(regs[max(0, k0 - 1 + i - sh)][name] >> b) & 1 for i in range(M)])
            if ref.min() == ref.max(): continue
            for q in range(4):
                for inv in (0, 1):
                    m = (V[4:, q, :] == (ref[4:, None] ^ inv)).mean(0); j = np.argsort(-m)[:3]
                    for x in j: best.append((round(float(m[x]), 3), int(s.c.net[x]), q, sh, "NOT" if inv else ""))
        best.sort(key=lambda z: (-z[0], -gc[z[1]])); seen = set(); out = []
        for z in best:
            if z[1] not in seen: seen.add(z[1]); out.append(f"{z[0]} net {z[1]}({gc[z[1]]}g) q{z[2]} shift {z[3]} {z[4]}")
            if len(out) >= 4: break
        print(f"{name}{b}:", " | ".join(out) if out else "constant in the reference")
