import sys, numpy as np
sys.path.insert(0, sys.argv[2])
from sm5a_emu import lfsr_next, DATA_COLUMNS, disasm
b = np.load(sys.argv[1]).astype(np.int32)
mins = np.load(sys.argv[1].replace("rom_bits", "rom_mins"))
for j in map(int, sys.argv[3].split(",")):
    print(f"=== column j={j}")
    pl = 0; i = 0
    while i < 63:
        v = sum(int(b[pl, 30 * g + j]) << g for g in range(8))
        amb = [g for g in range(8) if abs(mins[pl, 30 * g + j] - 100) < 20]
        p = None
        if v in (0x5e, 0x5f):
            p2 = lfsr_next(pl); p = sum(int(b[p2, 30 * g + j]) << g for g in range(8))
        print(f"  {pl:02X}: {v:02X}  {disasm(v, p):10s}" + (f"   (weak bits {amb})" if amb else ""))
        pl = lfsr_next(pl); i += 1
        if v in (0x5e, 0x5f):
            print(f"  {pl:02X}: {p:02X}  (param)"); pl = lfsr_next(pl); i += 1
