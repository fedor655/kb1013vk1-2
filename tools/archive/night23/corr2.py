"""corr2.py nl.json state cycles [from=200] : nets of the free run that repeat bits of the reference registers (ACC, BL, BM, C, SKIP, R, BP, stack, RAM digits) ; reference with the chip's divider phase"""
import sys; sys.path.insert(0, "../t"); from simlib import *
opt = dict(a.split("=") for a in sys.argv[4:]); s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); F = int(opt.get("from", 200)); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
seq = []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; regs = []
while len(seq) < N + 8:
    n0 = len(seq); cpu.step(); st = cpu.stack; r = dict(ACC=cpu.acc, BL=cpu.bl, BM=cpu.bm, C=cpu.c, SK=int(cpu.skip), R=cpu.r, BP=cpu.bp & 15, SL=st & 63, SU=st >> 6 & 15, DIV=cpu.div >> 11 & 15)
    for a in opt.get("ram", "").split(","):
        if a: r["M" + a] = cpu.ram[int(a, 16)] & 15
    for _ in range(len(seq) - n0): regs.append(dict(r))
ad = [q if q < 0x700 else 0x700 | (q & 63) for q in seq]; V = np.zeros((N, 4, len(s.c.net)), np.uint8); k0 = None
for i in range(N):
    for q in range(4): s.quarter(); V[i, q] = s.c.state()
    if i == 0: a = s.addr(); k0 = next(k for k in range(1, 8) if ad[k] == a)
print("cycle 0 = step", k0, "registers seen:", {k: sorted({r[k] for r in regs}) for k in regs[0]}); gc = collections.Counter(t["g"] for t in s.T); IDX = np.arange(F, N)
tog = V[F:, 3].min(0) != V[F:, 3].max(0); print("nets that move:", int(tog.sum()), "of", len(tog))
WID = dict(BL=4, BM=3, ACC=4, C=1, SK=1, R=4, BP=4, SL=6, SU=4, DIV=4)
for name in ([z for z in opt['reg'].split(',')] if 'reg' in opt else regs[0]):
    for b in range(WID.get(name, 4)):
        best = []; refb = np.array([r[name] >> b & 1 for r in regs])
        for sh in (-1, 0, 1, 2):
            ref = refb[np.maximum(0, k0 - 1 + IDX - sh)]
            if ref.min() == ref.max(): continue
            for q in range(4):
                m = (V[F:, q, :] == ref[:, None]).mean(0)
                for inv, mm in ((0, m), (1, 1 - m)):
                    for x in np.argsort(-mm)[:int(opt.get('top', 4))]: best.append((round(float(mm[x]), 4), int(s.c.net[x]), q, sh, "NOT" if inv else ""))
        best = [z for z in best if gc[z[1]] >= int(opt.get('mg', 0))]; best.sort(key=lambda z: (-z[0], -gc[z[1]])); seen = set(); out = []
        for z in best:
            if z[1] not in seen: seen.add(z[1]); out.append(f"{z[0]} {z[4]}{z[1]}({gc[z[1]]}g) q{z[2]} sh{z[3]}")
            if len(out) >= int(opt.get('n', 4)): break
        print(f"{name}{b}:", " | ".join(out) if out else "constant")
