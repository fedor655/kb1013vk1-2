"""disp.py nl state cycles [from=200] : nets that repeat the display registers of the reference (W = O, W' = OX), with gates, sampled at the end of the cycle"""
import sys; sys.path.insert(0, "../t"); from simlib import *
opt = dict(a.split("=") for a in sys.argv[4:]); s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); F = int(opt.get("from", 200)); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
seq = []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; regs = []
while len(seq) < N + 8:
    n0 = len(seq); cpu.step(); r = tuple(cpu.ox) + tuple(cpu.o) + (cpu.bp, cpu.mx)
    for _ in range(len(seq) - n0): regs.append(r)
R = np.array(regs, np.uint8); f = lambda q: q if q < 0x700 else 0x700 | (q & 63); V = np.zeros((N, len(s.c.net)), np.uint8)
for i in range(N):
    s.cycle(); V[i] = s.c.state()
    if i == 0: k0 = next(k for k in range(1, 8) if f(seq[k]) == s.addr())
print("distinct values:", {f"W'{j}" if j < 9 else f"W{j - 9}": sorted(set(R[:N, j].tolist())) for j in range(18)}); gc = collections.Counter(t["g"] for t in s.T); pos = {}
for t in s.T:
    for k in "sdg": pos.setdefault(t[k], (round(t["x"]), round(t["y"])))
net = [int(n) for n in s.c.net]; I = np.arange(F, N - 1); out = {}; mv = V[F:].min(0) != V[F:].max(0)
for j in range(18):
    for b in range(4):
        w = R[:, j] >> b & 1
        if w[F:N].min() == w[F:N].max(): print(f"{'W-' if j < 9 else 'W '}{j % 9}.{b} constant {w[F]}"); continue
        best = []
        for sh in (0, 1, 2, 3):
            m = (V[I][:, mv] == w[k0 - 1 + I - sh][:, None]).mean(0); ix = np.nonzero(mv)[0]
            for inv, mm in ((0, m), (1, 1 - m)):
                for x in np.argsort(-mm)[:6]: best.append((round(float(mm[x]), 4), ("NOT" if inv else "") + str(net[ix[x]]), gc[net[ix[x]]], pos.get(net[ix[x]]), sh))
        best.sort(key=lambda z: (-z[0], -z[2])); out[(j, b)] = best; print(f"{'W-' if j < 9 else 'W '}{j % 9}.{b} toggles {int((w[F + 1:N] != w[F:N - 1]).sum())}:", " ".join(f"{z[0]} {z[1]}({z[2]}g){z[3]}+{z[4]}" for z in best[:3]))
