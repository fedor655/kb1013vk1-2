"""ramsee.py nl state cycles : the RAM of the reference at that moment and the nets that hold each written digit (bit by bit), looked for among the nets of the RAM block"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
seq, hist = [], []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
    def ram_w(self, v): hist.append((len(seq), self.bm, self.bl, v & 15, disasm(self.op, self.param).split(";")[0])); super().ram_w(v)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; rams = []
while len(seq) < N + 8:
    n0 = len(seq); cpu.step(); r = list(cpu.ram)
    for _ in range(len(seq) - n0): rams.append(r)
print("writes of a non-zero value:", [h for h in hist if h[3]][:60]); R = np.array(rams, np.uint8)
print("digits that change:", [f"{a >> 4}.{a & 15:X}: {sorted(set(R[:N, a].tolist()))}" for a in range(0x80) if R[:N, a].min() != R[:N, a].max()])
V = np.zeros((N, len(s.c.net)), np.uint8)
for i in range(N): s.cycle(); V[i] = s.c.state()
pos = {}
for t in s.T:
    for k in "sdg": pos.setdefault(t[k], (t["x"], t["y"]))
net = [int(n) for n in s.c.net]
for a in range(0x80):
    for b in range(4):
        ref = R[:, a] >> b & 1
        if ref[:N].min() == ref[:N].max(): continue
        best = []
        for sh in (0, 1, 2, 3):
            I = np.arange(5, N - 1); m = (V[I] == ref[I + 1 - sh + 1 - 1][:, None]).mean(0)
            for inv, mm in ((0, m), (1, 1 - m)):
                for x in np.argsort(-mm)[:3]: best.append((round(float(mm[x]), 4), ("NOT" if inv else "") + str(net[x]), pos.get(net[x]), sh))
        best.sort(key=lambda z: -z[0]); print(f"M{a >> 4}.{a & 15:X} bit {b}:", best[:4])
