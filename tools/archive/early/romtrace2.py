import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, DATA_COLUMNS, disasm
bits = np.load(sys.argv[1]); N = int(sys.argv[3]); skipn = int(sys.argv[4]) if len(sys.argv) > 4 else 0
def h1():
    m = {}
    for p in range(29):
        s = p if p <= 16 else p + 1
        pair, side = s >> 1, s & 1
        s1 = 2 * pair + 1 if pair % 2 == 0 else 2 * pair
        s2 = 2 * pair if pair % 2 == 0 else 2 * pair + 1
        m[s1 if side == 0 else s2] = p
    return m
pm = h1()
jof = {p: j for j, p in pm.items()}
cpu = SM5A(rom_from_bits(bits, pm))
n = [0]
def tr(pc, op):
    if skipn <= n[0] < skipn + N:
        p = cpu.param if op in (0x5e, 0x5f) else None
        print(f"{pc >> 6:02d}(j{jof.get(pc >> 6, -1):02d}):{pc & 0x3f:02X} {op:02X} {disasm(op, p):9s} A={cpu.acc:X} B={cpu.bm:X}{cpu.bl:X} C={cpu.c} su={cpu.get_su():X} cb={cpu.cb} sub={int(cpu.rsub)} stk={cpu.stack:03X}")
    n[0] += 1
cpu.trace = tr
cpu.run_ticks(20000)
