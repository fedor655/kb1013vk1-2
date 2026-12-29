"""tail.py nl state from to : chip (address / IR in the four quarters) beside the reference (pc op acc M skip div C)"""
import sys; sys.path.insert(0, "../t"); from simlib import *
s = Sim(sys.argv[1]); s.load(sys.argv[2]); A, Z = int(sys.argv[3]), int(sys.argv[4]); rst = s.dev(8043, 1320.5)["g"]; s9 = s.dev(6674, 3058.5)["d"]; n9 = 0
while s.get(rst) == 0 and s.n < 9000:
    was = s.get(s9); s.quarter()
    if was == 0 and s.get(s9) == 1: n9 = s.n
while s.q: s.quarter()
seq = []
class Rec(SM5A):
    def rom_r(self, pc): seq.append(pc & 0x7ff); return super().rom_r(pc)
cpu = Rec(s.rom); cpu.reset(); cpu.div = (0x4000 + 2 * (s.n - 1 - n9)) & 0x7fff; info = []
while len(seq) < Z + 8:
    n0 = len(seq); sk = cpu.skip; d0 = cpu.div; cpu.step(); m = cpu.ram_r()
    for _ in range(len(seq) - n0): info.append(f"{'(skipped)' if sk else disasm(cpu.op, cpu.param).split(';')[0]:14s} -> acc {cpu.acc:X} M[{cpu.bm}.{cpu.bl:X}]={m:X} skip {int(cpu.skip)} C {cpu.c} div {d0:04X}")
f = lambda q: q if q < 0x700 else 0x700 | (q & 63)
for i in range(Z):
    r = []
    for q in range(4): s.quarter(); r.append(f"{s.addr():03X}:{s.ir():02X}")
    if i == 0: k0 = next(k for k in range(1, 8) if f(seq[k]) == s.addr())
    if i >= A: k = k0 + i; print(f"{k:5d} n{s.n} {' '.join(r)} | {f(seq[k]):03X} {s.rom[f(seq[k])]:02X} {info[k]}")
