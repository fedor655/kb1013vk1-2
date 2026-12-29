import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim("a113p.json"); s.load("../out/stp.npz"); N = 4110; rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
seq = []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; regs, ops = [], []
while len(seq) < N + 8:
    n0 = len(seq); sk = cpu.skip; cpu.step()
    for _ in range(len(seq) - n0): regs.append(cpu.acc); ops.append(-1 if sk else cpu.op)
# nets of the cell rows x 5000 .. 6900, y 3150 .. 3500
P = {}
for t in s.T:
    if 5000 < t["x"] < 6900 and 3150 < t["y"] < 3500:
        for k in "gsd":
            if t[k] not in s.VDD | s.VSS: P.setdefault(t[k], (t["x"], t["y"]))
nets = sorted(P); ix = {int(v): i for i, v in enumerate(s.c.net)}; col = [ix[n] for n in nets]; V = np.zeros((N, 4, len(nets)), np.uint8)
for i in range(N):
    for q in range(4): s.quarter(); V[i, q] = s.c.state()[col]
gc = collections.Counter(t["g"] for t in s.T); k0 = 2; ops = np.array(ops); A = np.array(regs); print("ops used:", {disasm(o, 0).split()[0] if o >= 0 else "(skipped)": int(c) for o, c in collections.Counter(ops[:N].tolist()).most_common(40)})
for b in range(4):
    best = []
    for sh in (0, 1, 2):
        I = np.arange(20, N - 3); ref = (A[k0 - 1 + I] >> b) & 1
        for q in range(4):
            m = (V[I + sh, q] == ref[:, None]).mean(0)
            for inv, mm in ((0, m), (1, 1 - m)):
                for x in np.argsort(-mm)[:5]: best.append((round(float(mm[x]), 3), nets[x], sh, q, inv))
    best.sort(key=lambda z: -z[0]); seen = set(); print(f"ACC{b}:")
    for z in best:
        if z[1] in seen: continue
        seen.add(z[1]); sh, q, inv = z[2:]; I = np.arange(20, N - 3); ref = (A[k0 - 1 + I] >> b) & 1; ok = (V[I + sh, q, nets.index(z[1])] ^ inv) == ref; o = ops[k0 - 1 + I]; by = collections.defaultdict(lambda: [0, 0])
        for a_, c_ in zip(o, ok): by[disasm(int(a_), 0).split()[0] if a_ >= 0 else "skipped"][int(c_)] += 1
        print("   ", z[0], ("NOT" if inv else "") + str(z[1]), f"({gc[z[1]]}g) at", P[z[1]], f"sh{sh}q{q}", {k: f"{v[1]}/{sum(v)}" for k, v in sorted(by.items(), key=lambda q_: -sum(q_[1]))[:14]})
        if len(seen) >= 4: break
