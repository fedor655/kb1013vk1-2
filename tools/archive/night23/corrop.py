"""corrop.py nl.json state cycles op_lo op_hi [reg=ACC] : match of nets with the bits of a reference register only right after the opcodes op_lo..op_hi (shift counted from the cycle in which the opcode is in the instruction register)"""
import sys; sys.path.insert(0, "../t"); from simlib import *
opt = dict(a.split("=") for a in sys.argv[6:]); s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); lo, hi = int(sys.argv[4], 16), int(sys.argv[5], 16); reg = opt.get("reg", "ACC"); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
seq = []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; regs, ops = [], []
while len(seq) < N + 8:
    n0 = len(seq); sk = cpu.skip; cpu.step(); r = dict(ACC=cpu.acc, BL=cpu.bl, BM=cpu.bm, C=cpu.c, M=cpu.ram_r())
    for _ in range(len(seq) - n0): regs.append(r); ops.append(-1 if sk else cpu.op)
ad = [q if q < 0x700 else 0x700 | (q & 63) for q in seq]; V = np.zeros((N, 4, len(s.c.net)), np.uint8); k0 = None
for i in range(N):
    for q in range(4): s.quarter(); V[i, q] = s.c.state()
    if i == 0: a = s.addr(); k0 = next(k for k in range(1, 8) if ad[k] == a)
gc = collections.Counter(t["g"] for t in s.T); I = np.array([i for i in range(8, N - 4) if lo <= ops[k0 - 1 + i] <= hi]); vals = [regs[k0 - 1 + i][reg] for i in I]; print(len(I), "samples; values", collections.Counter(vals)); pos = {}
for t in s.T:
    for k in "gsd": pos.setdefault(t[k], (t["x"], t["y"]))
for b in range(4):
    ref = (np.array(vals) >> b) & 1; best = []
    if ref.min() == ref.max(): print(f"{reg}{b}: constant"); continue
    for sh in (0, 1, 2):
        for q in range(4):
            m = (V[I + sh, q, :] == ref[:, None]).mean(0)
            for inv, mm in ((0, m), (1, 1 - m)):
                for x in np.argsort(-mm)[:40]:
                    if mm[x] > .985: best.append((sh * 4 + q, -round(float(mm[x]), 3), int(s.c.net[x]), "NOT" if inv else ""))
    best.sort(); seen = set(); out = []
    for z in best:
        if z[2] not in seen: seen.add(z[2]); out.append(f"{z[3]}{z[2]}({gc[z[2]]}g) sh{z[0] // 4}q{z[0] % 4} {-z[1]} @{pos[z[2]][0]:.0f},{pos[z[2]][1]:.0f}")
    print(f"{reg}{b}:", len(out), " | ".join(out[:40]))
