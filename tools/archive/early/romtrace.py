import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import SM5A, rom_from_bits, DATA_COLUMNS, disasm
bits = np.load(sys.argv[1]); mode = sys.argv[3]; N = int(sys.argv[4])
pm = {j: (k if mode == "k" else 28 - k) for k, j in enumerate(DATA_COLUMNS)}
cpu = SM5A(rom_from_bits(bits, pm))
n = [0]
def tr(pc, op):
    if n[0] < N:
        p = cpu.param if op in (0x5e, 0x5f) else None
        print(f"{pc >> 6:02d}:{pc & 0x3f:02X}  {op:02X}  {disasm(op, p):10s} A={cpu.acc:X} BL={cpu.bl:X} BM={cpu.bm:X} C={cpu.c} su={cpu.get_su():X} cb={cpu.cb} rsub={int(cpu.rsub)}")
    n[0] += 1
cpu.trace = tr
cpu.run_ticks(4000)
