"""acctrace.py nl state cycles [from=0] [show=60] : the accumulator of the chip (NOT of the four PLA lines) in the four quarters beside the reference"""
import sys; sys.path.insert(0, "../t"); from simlib import *
opt = dict(a.split("=") for a in sys.argv[4:]); s = Sim(sys.argv[1]); s.load(sys.argv[2]); N = int(sys.argv[3]); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
AC = [s.dev(x, y, "n", 1)["d"] for x, y in ((5105, 3278.5), (5733, 3281.5), (6105.5, 3282.5), (6643.5, 3284.5))]; WD = [s.dev(x, y, "n", 1)["d"] for x, y in ((3696, 3272.5), (4697, 3276.5), (5880, 3282), (6790.5, 3285.5))]; print("ACC lines", AC, "write data", WD)
seq = []; ops = []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; info = []
while len(seq) < N + 8:
    n0 = len(seq); sk = cpu.skip; cpu.step(); m = cpu.ram_r()
    for _ in range(len(seq) - n0): info.append((("(skip) " if sk else "") + disasm(cpu.op, cpu.param).split(";")[0].strip(), cpu.acc, m, cpu.bm, cpu.bl, int(cpu.skip), cpu.c))
f = lambda q: q if q < 0x700 else 0x700 | (q & 63); F = int(opt.get("from", 0)); S = int(opt.get("show", 60)); bad = 0
for i in range(N):
    r = []
    for q in range(4): s.quarter(); r.append("".join(str(1 - s.get(n)) for n in AC[::-1]) + "/" + "".join(str(1 - s.get(n)) for n in WD[::-1]))
    if i == 0: k0 = next(k for k in range(1, 8) if f(seq[k]) == s.addr())
    if F <= i < F + S: j = k0 + i - 1; print(f"{j:5d} {' '.join(r)} IR {s.ir():02X} | {info[j][0]:12s} acc {info[j][1]:04b} M{info[j][3]}.{info[j][4]:X}={info[j][2]:04b} skip {info[j][5]} C {info[j][6]}")
